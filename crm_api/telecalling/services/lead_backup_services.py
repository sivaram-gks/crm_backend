import json
from datetime import timedelta

from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone

from telecalling.models import (
    Lead, LeadBackup, CallDetails, FollowUp, LossLeadDetail, DeletedDataLog,
)


def normalize_mobile(mobile_no):
    digits = "".join(ch for ch in str(mobile_no or "") if ch.isdigit())
    return digits[-10:]


def build_lead_snapshot(lead):
    from utils.date_format import format_org_datetime
    org = getattr(lead, "organization", None)

    calls = list(
        CallDetails.objects.filter(lead=lead)
        .order_by("-called_at")
        .values(
            "connection_status", "call_direction",
            "conversation_summary", "duration_seconds", "called_at",
        )
    )
    for c in calls:
        if c.get("called_at"):
            c["called_at"] = format_org_datetime(c["called_at"], org)

    followups = list(
        FollowUp.objects.filter(lead=lead)
        .order_by("-scheduled_at")
        .values("scheduled_at", "is_attended", "notes")
    )
    for f in followups:
        if f.get("scheduled_at"):
            f["scheduled_at"] = format_org_datetime(f["scheduled_at"], org)
    loss_detail = (
        LossLeadDetail.objects.filter(lead=lead)
        .select_related("loss_reason")
        .first()
    )

    snapshot = {
        "full_name": lead.full_name,
        "email": lead.email,
        "mobile_no": lead.mobile_no,
        "last_stage": lead.pipeline_stage.name if lead.pipeline_stage else None,
        "archived_assigned_to": (
            (lead.assigned_to.get_full_name() or lead.assigned_to.username)
            if lead.assigned_to else None
        ),
        "loss_reason": (
            loss_detail.loss_reason.name
            if loss_detail and loss_detail.loss_reason else None
        ),
        "detailed_reason": loss_detail.detailed_reason if loss_detail else None,
        "total_calls": len(calls),
        "call_history": calls,
        "follow_ups": followups,
    }
    return json.loads(json.dumps(snapshot, cls=DjangoJSONEncoder))


@transaction.atomic
def archive_and_delete_loss_lead(lead):
    snapshot = build_lead_snapshot(lead)
    LeadBackup.objects.create(
        organization=lead.organization,
        original_lead_id=lead.id,
        mobile_no=normalize_mobile(lead.mobile_no),
        full_name=lead.full_name,
        snapshot=snapshot,
    )
    DeletedDataLog.objects.create(
        organization=lead.organization,
        table_name="telecalling_lead",
        row_id=lead.id,
        data=snapshot,
    )
    lead.delete()


def cleanup_loss_leads():
    cutoff = timezone.now() - timedelta(days=7)
    loss_leads = Lead.objects.filter(
        pipeline_stage__stage_type="closed_lost",
        updated_at__lte=cutoff,
    ).select_related("organization", "pipeline_stage")

    archived, failed = 0, 0
    for lead in loss_leads.iterator():
        try:
            archive_and_delete_loss_lead(lead)
            archived += 1
        except Exception as e:
            failed += 1
    return {"archived": archived, "failed": failed}


def get_previous_history(lead, full=False):
    qs = LeadBackup.objects.filter(
        organization=lead.organization,
        mobile_no=normalize_mobile(lead.mobile_no),
    ).order_by("-archived_at")

    if full:
        return list(qs.values("id", "original_lead_id", "full_name", "snapshot", "archived_at"))

    return [
        {
            "id": b.id,
            "archived_at": b.archived_at,
            "last_stage": b.snapshot.get("last_stage"),
            "total_calls": b.snapshot.get("total_calls"),
        }
        for b in qs
    ]
