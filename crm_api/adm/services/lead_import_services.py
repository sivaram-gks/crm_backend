import logging

import re

from collections import Counter, defaultdict



from django.contrib.auth import get_user_model

from django.core.validators import validate_email

from django.core.exceptions import ValidationError as DjangoValidationError

from django.db import transaction

from django.db.models import Q

from django.utils import timezone

from rest_framework.exceptions import ValidationError



from telecalling.models import Lead, CampaignName, LeadSource, PipelineStage

from telecalling.tasks.notification_task import (

    send_lead_assigned_notification

)

from telecalling.tasks.on_demand_pool_task import broadcast_new_pool_lead_task

from adm.services.meta_webhook_services import is_lead_eligible_agent

from adm.models import Organization

from adm.tasks.export_task import trigger_dashboard_update_task



logger = logging.getLogger(__name__)



User = get_user_model()





def _parse_import_datetime(raw_val):
    """Parse common date/datetime strings into a timezone-aware datetime, or return None if invalid."""
    val = str(raw_val or "").strip()
    if not val:
        return None
    from datetime import datetime as _dt
    from django.utils.dateparse import parse_datetime, parse_date

    dt = parse_datetime(val)
    if dt is not None:
        return timezone.make_aware(dt) if timezone.is_naive(dt) else dt

    d = parse_date(val)
    if d is not None:
        return timezone.make_aware(_dt.combine(d, _dt.min.time()))

    for fmt in (
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y %I:%M %p",
        "%d-%m-%Y %I:%M:%S %p",
        "%d-%m-%Y",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %I:%M %p",
    ):
        try:
            parsed = _dt.strptime(val, fmt)
            return timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed
        except ValueError:
            continue
    return None


def verify_lead_rows(user=None, rows=None, **kwargs):

    """

    Validates a list of lead dictionaries before final submission.

    - Checks required name and valid 10-digit mobile number

    - Validates email format if provided

    - Checks duplicate mobile numbers within the payload

    - Ultra-fast indexed B-tree check for existing mobile numbers in DB

    """

    if rows is None or not isinstance(rows, list):

        raise ValidationError("Rows must be a list.")

    if len(rows) == 0:

        raise ValidationError("Rows list cannot be empty.")

    if len(rows) > 25000:

        raise ValidationError("Maximum limit of 25,000 leads exceeded per request.")



    org = getattr(user, "organization", None) if user and getattr(user, "is_authenticated", False) else None

    from telecalling.models import PipelineStage, Priority, LossReason, LeadSource, CourseName
    org_filter = Q(organization=org) | Q(organization__isnull=True) if org else Q()

    valid_stages = set()
    for st in PipelineStage.objects.filter(org_filter, is_active=True):
        if st.name:
            valid_stages.add(st.name.strip().lower())
        if st.display_value:
            valid_stages.add(st.display_value.strip().lower())

    valid_tags = set()
    for pr in Priority.objects.filter(org_filter, is_active=True):
        if pr.name:
            valid_tags.add(pr.name.strip().lower())
        if pr.display_value:
            valid_tags.add(pr.display_value.strip().lower())
    for lr in LossReason.objects.filter(org_filter, is_active=True):
        if lr.name:
            valid_tags.add(lr.name.strip().lower())

    valid_sources = {
        s.name.strip().lower()
        for s in LeadSource.objects.filter(org_filter, is_active=True)
        if s.name
    }

    valid_courses = {
        c.course_name.strip().lower()
        for c in CourseName.objects.filter(org_filter, is_active=True)
        if c.course_name
    }

    normalized_rows = []

    errors_by_row = []

    mobile_counts = Counter()



    for row_number, row in enumerate(rows, start=1):

        if not isinstance(row, dict):

            normalized_rows.append({})

            errors_by_row.append([{

                "field": "row",

                "message": "Each row must be an object."

            }])

            continue



        name = str(row.get("name") or "").strip()

        email = str(row.get("email") or "").strip().lower()

        raw_mobile = re.sub(r"\D", "", str(row.get("mobile") or ""))

        mobile = raw_mobile[-10:] if len(raw_mobile) >= 10 else raw_mobile

        campaign_id = row.get("campaign_id")

        source_id = row.get("source_id")

        assigned_to_id = row.get("assigned_to_id")

        pipeline_stage_id = row.get("pipeline_stage_id")
        stage_str = str(row.get("stage") or "").strip()
        tag_str = str(row.get("tag") or "").strip()
        follow_up_date_str = str(row.get("follow_up_date") or "").strip()
        course_name_str = str(row.get("course_name") or "").strip()
        source_str = str(row.get("source") or "").strip()
        creation_date_str = str(row.get("creation_date") or "").strip()

        normalized_rows.append({

            "name": name,

            "email": email,

            "mobile": mobile,

            "campaign_id": campaign_id,

            "source_id": source_id,

            "assigned_to_id": assigned_to_id,

            "pipeline_stage_id": pipeline_stage_id,

            "stage": stage_str,

            "tag": tag_str,

            "follow_up_date": follow_up_date_str,

            "course_name": course_name_str,

            "source": source_str,

            "creation_date": creation_date_str,

        })



        errors = []



        if stage_str and stage_str.lower() not in valid_stages:
            errors.append({"field": "stage", "message": f"Invalid stage: {stage_str}"})

        if tag_str and tag_str.lower() not in valid_tags:
            errors.append({"field": "tag", "message": f"Invalid tag/reason: {tag_str}"})

        if follow_up_date_str and _parse_import_datetime(follow_up_date_str) is None:
            errors.append({"field": "follow_up_date", "message": f"Invalid follow_up_date format: {follow_up_date_str}"})

        if creation_date_str and _parse_import_datetime(creation_date_str) is None:
            errors.append({"field": "creation_date", "message": f"Invalid creation_date format: {creation_date_str}"})

        if source_str and source_str.lower() not in valid_sources:
            errors.append({"field": "source", "message": f"Invalid source: {source_str}"})

        if course_name_str and valid_courses and course_name_str.lower() not in valid_courses:
            errors.append({"field": "course_name", "message": f"Invalid course_name: {course_name_str}"})

        if not name:

            errors.append({

                "field": "name",

                "message": "Name is required."

            })



        if email:

            try:

                validate_email(email)

            except DjangoValidationError:

                errors.append({

                    "field": "email",

                    "message": "Enter a valid email address."

                })



        if not re.fullmatch(r"[6-9]\d{9}", mobile):

            errors.append({

                "field": "mobile",

                "message": "Enter a valid 10-digit mobile number."

            })

        else:

            mobile_counts[mobile] += 1



        errors_by_row.append(errors)



    # 1. Intra-payload Duplicate Check

    for index, row in enumerate(normalized_rows):

        mobile = row.get("mobile")

        if mobile and mobile_counts[mobile] > 1:

            errors_by_row[index].append({

                "field": "mobile",

                "message": "This mobile number is duplicated in the uploaded data."

            })



    # 2. Database Duplicate Check via Fast Indexed IN Query

    valid_mobiles = {

        row["mobile"][-10:]

        for row in normalized_rows

        if row.get("mobile") and re.fullmatch(r"[6-9]\d{9}", row["mobile"][-10:])

    }



    existing_mobiles = set()

    if valid_mobiles:

        possible_formats = []

        for m in valid_mobiles:

            possible_formats.extend([m, f"+91 {m}", f"+91{m}", f"91{m}"])



        for i in range(0, len(possible_formats), 5000):

            chunk = possible_formats[i:i+5000]

            lead_qs = Lead.objects.filter(mobile_no__in=chunk)

            if org:

                org_id = getattr(org, "id", org)

                lead_qs = lead_qs.filter(Q(organization_id=org_id) | Q(organization__isnull=True))



            for db_mob in lead_qs.values_list("mobile_no", flat=True):

                clean_db_mob = re.sub(r"\D", "", str(db_mob or ""))[-10:]

                if clean_db_mob:

                    existing_mobiles.add(clean_db_mob)



    for index, row in enumerate(normalized_rows):

        row_mob = row.get("mobile", "")[-10:]

        if row_mob in existing_mobiles:

            errors_by_row[index].append({

                "field": "mobile",

                "message": "A lead with this mobile number already exists."

            })



    error_count = sum(len(errors) for errors in errors_by_row)



    return {

        "total_rows": len(rows),

        "valid_rows": sum(not errors for errors in errors_by_row),

        "invalid_rows": sum(bool(errors) for errors in errors_by_row),

        "error_count": error_count,

        "rows": [

            {

                "row_number": index + 1,

                "errors": errors,

            }

            for index, errors in enumerate(errors_by_row)

        ],

        "normalized_rows": normalized_rows,

    }





def _notify_assigned_safely(lead_ids, assigned_to_id, by_id):

    try:

        send_lead_assigned_notification(lead_ids, assigned_to_id, assigned_by_id=by_id)

    except Exception:

        logger.exception("Bulk lead notification failed for user %s", assigned_to_id)





def submit_lead_rows(user=None, rows=None, campaign_id=None, source_id=None, assigned_to_id=None, pipeline_stage_id=None, **kwargs):

    """

    Submits validated lead rows to the database in bulk:

    - Validates mandatory campaign_id and active assigned telecallers

    - Pre-fetches foreign keys into memory (zero DB queries inside the loop)

    - Distributes leads round-robin among active agents of the campaign

    - Performs atomic Lead.objects.bulk_create(batch_size=1000)

    - Triggers notification tasks and real-time dashboard updates

    """

    if rows is None or not isinstance(rows, list):

        raise ValidationError("Rows must be a list.")

    if len(rows) == 0:

        raise ValidationError("Rows list cannot be empty.")



    if not campaign_id:

        raise ValidationError("campaign_id is required.")



    default_campaign = CampaignName.objects.filter(id=campaign_id).first()

    if not default_campaign:

        raise ValidationError(f"Campaign with ID {campaign_id} not found.")



    # 1. Telecallers Check for Default Campaign (Skip check if campaign is on-demand or leads are unassigned)

    dist_type = str(getattr(default_campaign, 'lead_distribution_type', '') or '').strip().lower()

    is_on_demand = dist_type in ['on_demand', 'manual', 'unassigned']



    campaign_telecallers = [

        u for u in default_campaign.assigned_agents.filter(is_active=True).prefetch_related('user_roles__role')

        if is_lead_eligible_agent(u)

    ]

    if not is_on_demand and not assigned_to_id and not campaign_telecallers:

        raise ValidationError(f"No active eligible telecaller in campaign '{default_campaign.name}'. Please assign active telecallers to this campaign.")



    # 2. Run Verification

    result = verify_lead_rows(user=user, rows=rows)

    rows_validation_info = result.get("rows", [])

    normalized_rows = result.get("normalized_rows", [])



    org = getattr(user, "organization", None) if user and getattr(user, "is_authenticated", False) else None

    if not org:

        org = Organization.objects.first()



    default_source = LeadSource.objects.filter(id=source_id).first() if source_id else None



    default_stage = None

    if pipeline_stage_id:

        default_stage = PipelineStage.objects.filter(id=pipeline_stage_id).first()

    if not default_stage and default_campaign and default_campaign.pipeline_category:

        default_stage = PipelineStage.objects.filter(

            pipeline_category=default_campaign.pipeline_category,

            is_active=True

        ).order_by("order_no", "id").first()

    if not default_stage:

        default_stage = PipelineStage.objects.order_by("order_no", "id").first()



    # 3. Pre-fetch Foreign Keys & Agents into Memory (Zero DB Queries Inside Loop)

    campaign_cache = {c.id: c for c in CampaignName.objects.all()}

    campaign_agents_cache = {

        c.id: [

            u for u in c.assigned_agents.filter(is_active=True).prefetch_related('user_roles__role')

            if is_lead_eligible_agent(u)

        ]

        for c in CampaignName.objects.all()

    }

    source_cache = {s.id: s for s in LeadSource.objects.all()}

    stage_cache = {stg.id: stg for stg in PipelineStage.objects.all()}

    user_cache = {u.id: u for u in User.objects.filter(is_active=True)}



    rr_index = 0

    leads = []

    duplicate_count = 0

    duplicate_mobiles = []

    creator_info = f"{getattr(user, 'username', 'Admin')} (Lead Import)"

    now = timezone.now()



    for idx, row in enumerate(normalized_rows):

        row_errors = rows_validation_info[idx].get("errors", []) if idx < len(rows_validation_info) else []



        # Check if row has duplicate or mobile error

        is_duplicate_or_invalid = any(

            "duplicate" in str(err.get("message", "")).lower() or "already exists" in str(err.get("message", "")).lower()

            for err in row_errors

        )

        if is_duplicate_or_invalid:

            duplicate_count += 1

            if row.get("mobile"):

                duplicate_mobiles.append(row["mobile"])

            continue



        # If row has other required field errors (e.g. invalid name), skip

        has_blocking_errors = any(err.get("field") in ["name", "mobile", "email"] for err in row_errors)

        if has_blocking_errors:

            continue



        row_camp_id = row.get("campaign_id") or campaign_id

        row_src_id = row.get("source_id") or source_id

        row_tele_id = row.get("assigned_to_id") or assigned_to_id

        row_stage_id = row.get("pipeline_stage_id")



        camp = campaign_cache.get(row_camp_id) or default_campaign

        from telecalling.models import Priority, CourseName, FollowUp
        org_q = Q(organization=org) | Q(organization__isnull=True) if org else Q()

        row_source_name = (row.get("source") or "").strip().lower()
        src = None
        if row_source_name:
            src = LeadSource.objects.filter(org_q, name__iexact=row_source_name, is_active=True).first()
        elif row_src_id:
            src = source_cache.get(row_src_id)

        row_stage_name = (row.get("stage") or "").strip().lower()
        stage = None
        if row_stage_name:
            stage = PipelineStage.objects.filter(
                org_q, Q(name__iexact=row_stage_name) | Q(display_value__iexact=row_stage_name), is_active=True
            ).first()
        if not stage:
            stage = stage_cache.get(row_stage_id) or default_stage

        row_tag_name = (row.get("tag") or "").strip().lower()
        prio = None
        if row_tag_name:
            prio = Priority.objects.filter(
                org_q, Q(name__iexact=row_tag_name) | Q(display_value__iexact=row_tag_name), is_active=True
            ).first()

        row_course_name = (row.get("course_name") or "").strip().lower()
        course_obj = None
        if row_course_name:
            course_obj = CourseName.objects.filter(org_q, course_name__iexact=row_course_name, is_active=True).first()

        creation_dt = _parse_import_datetime(row.get("creation_date")) or now
        follow_up_dt = _parse_import_datetime(row.get("follow_up_date"))



        row_campaign_agents = campaign_agents_cache.get(camp.id, []) if camp else campaign_telecallers

        row_is_on_demand = str(getattr(camp, 'lead_distribution_type', '') or '').strip().lower() in ['on_demand', 'manual', 'unassigned']



        if not row_is_on_demand and not assigned_to_id and camp and not row_campaign_agents:

            raise ValidationError(f"No active telecaller in campaign '{camp.name}'.")



        tele_user = None

        if row_tele_id:

            cand = user_cache.get(row_tele_id)

            tele_user = cand if is_lead_eligible_agent(cand) else None

        elif not row_is_on_demand and not assigned_to_id:

            if row_campaign_agents:

                tele_user = row_campaign_agents[rr_index % len(row_campaign_agents)]

                rr_index += 1

            else:

                tele_user = None

        else:

            tele_user = None



        formatted_mobile = f"+91 {row['mobile']}" if row.get("mobile") else ""



        pipeline_obj = (stage.pipeline_category if stage else None) or (camp.pipeline_category if camp else None)

        lead_item = Lead(

            full_name=row.get("name") or "New Enquiry",

            email=row.get("email") or None,

            mobile_no=formatted_mobile or row.get("mobile", ""),

            pipeline=pipeline_obj,

            organization=org,

            campaign=camp,

            lead_source=src,

            assigned_to=tele_user,

            pipeline_stage=stage,

            priority=prio,

            course_name=course_obj,

            current_status="working",

            created_by=creator_info,

            enquiry_date=creation_dt,

            created_at=creation_dt,

        )

        if follow_up_dt:
            lead_item._pending_follow_up_dt = follow_up_dt

        leads.append(lead_item)



    # 4. Atomic Bulk Insertion & Notifications

    if leads:

        with transaction.atomic():

            Lead.objects.bulk_create(leads, batch_size=1000)

            followups_to_create = [
                FollowUp(
                    lead=ld,
                    organization=org,
                    telecaller=ld.assigned_to or user,
                    scheduled_at=ld._pending_follow_up_dt,
                    created_by=creator_info,
                )
                for ld in leads
                if getattr(ld, "_pending_follow_up_dt", None) is not None
            ]
            if followups_to_create:
                FollowUp.objects.bulk_create(followups_to_create, batch_size=1000)



            # Telecaller wise grouping for notifications

            assigned_map = defaultdict(list)

            for lead in leads:

                if lead.pk:

                    assigned_map[lead.assigned_to_id].append(lead.pk)



            for tc_id, ids in assigned_map.items():

                by_id = user.id if (user and tc_id != user.id) else None

                transaction.on_commit(

                    lambda uid=tc_id, ids=list(ids), by=by_id:

                        _notify_assigned_safely(ids, uid, by)

                )



        # Unassigned leads bulk pool refresh trigger

        if not assigned_to_id or None in assigned_map:

            try:

                user_org_id = org.id if org else (getattr(user, 'organization_id', None) if user else None)

                broadcast_pool_refresh_task(user_org_id)

            except Exception as _e:

                pass



        # Real-time WebSocket Dashboard Trigger

        try:

            trigger_dashboard_update_task()

        except Exception:

            pass



    if len(leads) == 0 and duplicate_count > 0:

        return {

            "status": "success",

            "created_count": 0,

            "duplicate_count": duplicate_count,

            "message": f"0 new leads added" ,

            "skipped_duplicates": duplicate_mobiles

        }



    msg_detail = f"{len(leads)} leads uploaded successfully",

    return {

        "status": "success",

        "created_count": len(leads),

        "duplicate_count": duplicate_count,

        "message": msg_detail,

        "skipped_duplicates": duplicate_mobiles

    }