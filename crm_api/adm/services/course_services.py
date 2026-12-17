from telecalling.models.courses import CourseName, Course, CoursePlan, CourseTiming
from telecalling.models.leads import Lead
from telecalling.models.delete_base_model import SafeDeleteModel
from adm.services.query_services import exec_raw_sql
from rest_framework.exceptions import APIException, ValidationError
from django.db import models
import re
import datetime
from datetime import date


def parse_hours(val):
    if not val:
        return None
    m = re.search(r'(\d+(?:\.\d+)?)', str(val))
    return float(m.group(1)) if m else None


def format_duration_display(val):
    if not val:
        return None
    s = str(val).strip()
    if s.isdigit():
        n = int(s)
        return f"{n} Months" if n > 1 else f"{n} Month"
    return s


def format_hours_display(val):
    if not val:
        return None
    s = str(val).strip()
    if re.match(r'^\d+(?:\.\d+)?$', s):
        return f"{s} Hrs"
    return s


def parse_time_slot_duration(time_str):
    if not time_str:
        return None
    parts = re.split(r'\s*(?:-|to)\s*', str(time_str), flags=re.IGNORECASE)
    if len(parts) != 2:
        return None
    def parse_time(t):
        t = t.strip()
        for fmt in ('%I:%M %p', '%I %p', '%H:%M', '%I:%M%p', '%I%p', '%H:%M:%S'):
            try:
                return datetime.datetime.strptime(t, fmt)
            except ValueError:
                pass
        return None
    t1, t2 = parse_time(parts[0]), parse_time(parts[1])
    if t1 and t2:
        diff = (t2 - t1).total_seconds() / 3600.0
        if diff < 0:
            diff += 24.0
        return diff
    return None


def validate_batch_time_with_plan(time_str, plan_obj):
    if not time_str or not plan_obj or not plan_obj.hours_per_day:
        return

    plan_hours = parse_hours(plan_obj.hours_per_day)
    slot_hours = parse_time_slot_duration(time_str)

    if plan_hours is not None and slot_hours is not None:
        if abs(slot_hours - plan_hours) > 0.05:
            raise ValidationError(f"Selected time slot ({time_str} = {slot_hours:g} hrs) does not match the plan duration requirement of {plan_hours:g} hrs/day.")


def generate_avatar_text(name):
    if not name:
        return ""
    words = name.strip().split()
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return name[:2].upper()


def get_user_name(user):
    if user and hasattr(user, 'is_authenticated') and user.is_authenticated:
        return user.get_full_name() or user.username
    return "System"


def fetch_courses_sidebar_service(search=None, user=None):
    org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None
    if not org and user and hasattr(user, 'organization_id') and user.organization_id:
        from adm.models import Organization
        org = Organization.objects.filter(id=user.organization_id).first()

    if org:
        queryset = CourseName.objects.filter(organization=org).order_by('-id')
    elif user and getattr(user, 'is_superuser', False):
        queryset = CourseName.objects.all().order_by('-id')
    else:
        return []

    if search:
        queryset = queryset.filter(course_name__icontains=search)

    queryset = queryset.annotate(
        plans_count_annotated=models.Count('plans', distinct=True),
        active_batches_annotated=models.Count(
            'courses',
            filter=models.Q(courses__is_active=True) & (
                (models.Q(courses__batch__isnull=False) & ~models.Q(courses__batch='')) |
                models.Q(courses__course_time__isnull=False)
            ),
            distinct=True
        )
    )

    return [
        {
            "id": c.id,
            "name": c.course_name or "",
            "status": "Active" if c.is_active else "Draft",
            "avatar_text": generate_avatar_text(c.course_name or ""),
            "plan_count": c.plans_count_annotated,
            "active_batches": c.active_batches_annotated
        }
        for c in queryset
    ]


def fetch_course_details_service(course_id, user=None):
    course_qs = CourseName.objects.filter(id=course_id)
    org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None
    if not org and user and hasattr(user, 'organization_id') and user.organization_id:
        from adm.models import Organization
        org = Organization.objects.filter(id=user.organization_id).first()
    if org:
        course_qs = course_qs.filter(organization=org)
    course_obj = course_qs.first()
    if not course_obj:
        return None

    stats_list = exec_raw_sql('D_COURSE_STATS', {'course_id': course_id})
    plans_list = exec_raw_sql('L_COURSE_PLANS_BY_COURSE', {'course_id': course_id})
    batches_list = exec_raw_sql('D_COURSE_BATCHES_BY_COURSE', {'course_id': course_id})

    default_stats = {"plans": 0, "batches": 0}
    stats = stats_list[0] if (stats_list and isinstance(stats_list, list) and len(stats_list) > 0) else default_stats
    stats.pop("enrolled", None)
    stats.pop("seats_left", None)

    cleaned_plans = []
    if plans_list and isinstance(plans_list, list):
        for p in plans_list:
            if isinstance(p, dict):
                p.pop("after_offer", None)
                p.pop("students_count", None)
                p.pop("is_highlighted", None)
                if p.get("duration"):
                    p["duration"] = format_duration_display(p["duration"])
                if p.get("hours_per_day"):
                    p["hours_per_day"] = format_hours_display(p["hours_per_day"])
                cleaned_plans.append(p)
            else:
                cleaned_plans.append(p)

    return {
        "id": course_obj.id,
        "name": course_obj.course_name or "",
        "status": "Active" if course_obj.is_active else "Draft",
        "avatar_text": generate_avatar_text(course_obj.course_name or ""),
        "stats": stats,
        "plans": cleaned_plans,
        "batches": batches_list or []
    }


def create_course_service(user, data):
    try:
        name = data.get("name", "").strip()
        status_str = data.get("status", "Active").strip()
        is_active = (status_str.lower() == "active")

        user_name_str = get_user_name(user)
        user_org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None

        name_check = CourseName.objects.filter(course_name__iexact=name)
        if user_org:
            name_check = name_check.filter(organization=user_org)
        if name_check.exists():
            raise ValidationError("A course with this name already exists.")

        course_obj = CourseName.objects.create(
            organization=user_org,
            course_name=name,
            is_active=is_active,
            created_by=user_name_str,
            updated_by=user_name_str
        )

        return fetch_course_details_service(course_obj.id)
    except (ValidationError, Exception) as e:
        if isinstance(e, ValidationError):
            raise e
        raise APIException(str(e))


def edit_course_service(user, data):
    course_id = data.get("course_id") or data.get("id")
    if not course_id:
        raise ValidationError("course_id is required.")

    user_org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None
    course_qs = CourseName.objects.filter(id=course_id)
    if user_org:
        course_qs = course_qs.filter(organization=user_org)
    course_obj = course_qs.first()
    if not course_obj:
        raise ValidationError("Course not found.")

    name = data.get("name")
    if name is not None:
        name = name.strip()
        name_check = CourseName.objects.filter(course_name__iexact=name).exclude(id=course_id)
        if user_org:
            name_check = name_check.filter(organization=user_org)
        if name_check.exists():
            raise ValidationError("A course with this name already exists.")
        course_obj.course_name = name

    status_str = data.get("status")
    if status_str is not None:
        course_obj.is_active = (status_str.strip().lower() == "active")

    user_name_str = get_user_name(user)
    course_obj.updated_by = user_name_str
    course_obj.save()

    return fetch_course_details_service(course_obj.id)


def create_course_plan_service(user, data):
    course_id = data.get("course_id")
    name = data.get("name", "").strip()
    price = data.get("price", "").strip()
    duration = data.get("duration")
    hours_per_day = data.get("hours_per_day")

    user_name_str = get_user_name(user)
    user_org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None

    course_obj = CourseName.objects.filter(id=course_id).first()
    if not course_obj:
        raise ValidationError("Course not found.")

    if not user_org and course_obj:
        user_org = getattr(course_obj, 'organization', None)

    existing_in_course = CoursePlan.objects.filter(course_name=course_obj, course_plan__iexact=name).exists()
    if existing_in_course:
        raise ValidationError("A plan with this name already exists in this course.")

    clean_price = re.sub(r'[^\d.]', '', str(price))
    numeric_fees = float(clean_price) if clean_price else 0.0

    plan_obj = CoursePlan.objects.create(
        organization=user_org,
        course_name=course_obj,
        course_plan=name,
        fee_amount=numeric_fees,
        duration=duration,
        hours_per_day=hours_per_day,
        created_by=user_name_str,
        updated_by=user_name_str
    )

    Course.objects.create(
        organization=user_org,
        course_name=course_obj,
        course_plan=plan_obj,
        course_fees=numeric_fees,
        starting_date=date.today(),
        closing_date=date.today(),
        total_seats=0,
        admission_count=0,
        seats_left=0,
        created_by=user_name_str,
        updated_by=user_name_str
    )

    return {
        "id": plan_obj.id,
        "name": plan_obj.course_plan,
        "price": price,
        "duration": duration,
        "hours_per_day": hours_per_day,
        "after_offer": None,
        "students_count": 0,
        "is_highlighted": False
    }


def edit_plan_service(user, plan_id, name=None, price=None, duration=None, hours_per_day=None, **kwargs):
    plan_obj = CoursePlan.objects.filter(id=plan_id).first()
    if not plan_obj:
        raise ValidationError("Plan not found.")

    if name is not None:
        name = name.strip()
        if CoursePlan.objects.filter(course_name=plan_obj.course_name, course_plan__iexact=name).exclude(id=plan_id).exists():
            raise ValidationError("A plan with this name already exists.")
        plan_obj.course_plan = name

    clean_price = ""
    if price is not None:
        clean_price = re.sub(r'[^\d.]', '', str(price))
        if clean_price:
            plan_obj.fee_amount = float(clean_price)

    if duration is not None:
        plan_obj.duration = duration

    if hours_per_day is not None:
        plan_obj.hours_per_day = hours_per_day

    user_name_str = get_user_name(user)
    plan_obj.updated_by = user_name_str
    plan_obj.save()

    p_courses = Course.objects.filter(course_plan=plan_obj)
    if price is not None and clean_price:
        p_courses.update(course_fees=float(clean_price))

    students_count = sum(c.admission_count or 0 for c in p_courses)
    fees = plan_obj.fee_amount or (p_courses[0].course_fees if p_courses and p_courses[0].course_fees else 0.0)

    price_str = price if price is not None else (f"₹{int(fees):,}" if fees > 0 else "₹0")

    return {
        "id": plan_obj.id,
        "name": plan_obj.course_plan,
        "price": price_str,
        "duration": plan_obj.duration,
        "hours_per_day": plan_obj.hours_per_day,
        "after_offer": None,
        "students_count": students_count,
        "is_highlighted": False
    }


def delete_course_plan_service(plan_id, course_id=None, user=None, **kwargs):
    plan_obj = CoursePlan.objects.filter(id=plan_id).first()
    if not plan_obj:
        raise ValidationError("Plan not found.")

    batch_count = Course.objects.filter(
        course_plan_id=plan_id
    ).filter(
        (models.Q(batch__isnull=False) & ~models.Q(batch='')) | models.Q(course_time__isnull=False)
    ).count()

    if batch_count > 0:
        raise ValidationError(f"Cannot delete plan. {batch_count} batches exist under this plan. Please delete all batches first.")

    lead_count = Lead.objects.filter(course_plan_id=plan_id).count()
    if lead_count > 0:
        raise ValidationError(f"Cannot delete plan '{plan_obj.course_plan}'. {lead_count} leads are associated with this plan.")

    user_id = getattr(user, 'id', None) if user else None
    for c in Course.objects.filter(course_plan_id=plan_id):
        try:
            c.save_delete(user_id=user_id)
        except Exception:
            super(SafeDeleteModel, c).delete()
    try:
        plan_obj.save_delete(user_id=user_id)
    except Exception:
        super(SafeDeleteModel, plan_obj).delete()
    return {"status": "success", "message": "Plan deleted successfully."}


def edit_course_batch_service(user, data):
    batch_id = data.get("batch_id")
    batch_obj = Course.objects.filter(id=batch_id).first()
    if not batch_obj:
        raise ValidationError("Batch not found.")

    filled = batch_obj.admission_count or 0

    new_total_seats = data.get("total_seats")
    if new_total_seats is not None:
        if new_total_seats < filled:
            raise ValidationError(f"Cannot be less than the {filled} seats already filled.")
        batch_obj.total_seats = new_total_seats

    if "name" in data and data["name"] is not None:
        batch_obj.batch = data["name"].strip().upper()

    if "days" in data and data["days"] is not None:
        batch_obj.days = data["days"].strip()

    if "plan" in data and data["plan"] is not None:
        plan_obj = CoursePlan.objects.filter(id=data["plan"]).first()
        if plan_obj:
            batch_obj.course_plan = plan_obj

    if "time" in data and data["time"] is not None:
        timing_str = data["time"].strip()
        timing_obj, _ = CourseTiming.objects.get_or_create(course_time=timing_str)
        batch_obj.course_time = timing_obj

    if "trainer" in data and data["trainer"] is not None:
        batch_obj.trainer = data["trainer"].strip() or None

    if "start_date" in data and data["start_date"] is not None:
        batch_obj.starting_date = data["start_date"]

    if "closing_date" in data and data["closing_date"] is not None:
        batch_obj.closing_date = data["closing_date"]

    user_name_str = get_user_name(user)
    batch_obj.updated_by = user_name_str

    # 🎯 Seats & Status calculation logic
    total = batch_obj.total_seats or 0
    batch_obj.seats_left = max(0, total - filled)
    batch_obj.status = "Open" if batch_obj.seats_left > 0 else "Closed"

    batch_obj.save()

    is_almost_full = (filled >= (total - 2)) if total > 0 else False

    return {
        "id": batch_obj.id,
        "name": batch_obj.batch or (batch_obj.course_time.course_time if batch_obj.course_time else f"Batch #{batch_obj.id}"),
        "plan": batch_obj.course_plan.id if batch_obj.course_plan else None,
        "plan_name": (batch_obj.course_plan.course_plan or "General") if batch_obj.course_plan else "General",
        "days": batch_obj.days or "Mon–Fri",
        "time": batch_obj.course_time.course_time if batch_obj.course_time else None,
        "trainer": batch_obj.trainer or None,
        "filled_seats": filled,
        "total_seats": total,
        "start_date": str(batch_obj.starting_date) if batch_obj.starting_date else None,
        "closing_date": str(batch_obj.closing_date) if batch_obj.closing_date else None,
        "note": "almost full" if is_almost_full else None
    }


def delete_course_batch_service(batch_id, user=None, **kwargs):
    batch_obj = Course.objects.filter(id=batch_id).first()
    if not batch_obj:
        raise APIException("Batch not found.")

    lead_count = Lead.objects.filter(course_id=batch_id).count()
    if lead_count > 0:
        raise ValidationError(f"Cannot delete batch. {lead_count} leads/students are assigned to this batch.")

    user_id = getattr(user, 'id', None) if user else None
    try:
        batch_obj.save_delete(user_id=user_id)
    except Exception:
        super(SafeDeleteModel, batch_obj).delete()
    return {"status": "success", "message": "Batch deleted successfully."}


def delete_course_service(course_id, user=None, **kwargs):
    user_org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None
    course_name_qs = CourseName.objects.filter(id=course_id)
    if user_org:
        course_name_qs = course_name_qs.filter(organization=user_org)
    course_name_obj = course_name_qs.first()
    if not course_name_obj:
        raise ValidationError("Course not found.")

    plan_count = CoursePlan.objects.filter(
        models.Q(course_name_id=course_id) | models.Q(courses__course_name_id=course_id)
    ).distinct().count()

    if plan_count > 0:
        raise ValidationError(f"Cannot delete course. {plan_count} plans exist under this course. Please delete all plans first.")

    lead_count = Lead.objects.filter(course_name_id=course_id).count()
    if lead_count > 0:
        raise ValidationError(f"Cannot delete course '{course_name_obj.course_name}'. {lead_count} leads are associated with this course.")

    user_id = getattr(user, 'id', None) if user else None
    for c in Course.objects.filter(course_name_id=course_id):
        try:
            c.save_delete(user_id=user_id)
        except Exception:
            super(SafeDeleteModel, c).delete()
    try:
        course_name_obj.save_delete(user_id=user_id)
    except Exception:
        super(SafeDeleteModel, course_name_obj).delete()
    return {"status": "success", "message": "Course deleted successfully."}


def create_batch_service(user, data):
    try:
        course_id = data.get("course_id")
        plan_id = data.get("plan")
        batch_name = data.get("name", "").strip().upper()
        time_str = data.get("time", "").strip()
        trainer_str = data.get("trainer", "").strip() or None
        days_str = data.get("days", "").strip() or "Mon–Fri"
        total_seats = data.get("total_seats", 20)
        start_date = data.get("start_date") or date.today()
        closing_date = data.get("closing_date") or date.today()

        if start_date and closing_date and closing_date < start_date:
            raise ValidationError("Closing date cannot be before starting date.")

        course_name_obj = CourseName.objects.filter(id=course_id).first()
        if not course_name_obj:
            raise ValidationError("Course not found.")

        user_org = getattr(user, 'organization', None) if (user and getattr(user, 'is_authenticated', False)) else None
        if not user_org and course_name_obj:
            user_org = getattr(course_name_obj, 'organization', None)

        plan_obj = CoursePlan.objects.filter(id=plan_id).first()
        if not plan_obj:
            raise ValidationError("Plan not found.")

        if plan_obj.course_name and plan_obj.course_name_id != course_name_obj.id:
            raise ValidationError("This plan does not belong to this course.")

        if time_str:
            validate_batch_time_with_plan(time_str, plan_obj)

        timing_obj = None
        if time_str:
            timing_obj, _ = CourseTiming.objects.get_or_create(
                course_name=course_name_obj,
                course_time=time_str,
                defaults={"is_active": True, "organization": user_org}
            )

        user_name_str = get_user_name(user)

        # 🎯 Seats & Status calculation logic
        total_seats_int = int(total_seats or 0)
        seats_left_val = max(0, total_seats_int - 0)
        status_val = "Open" if seats_left_val > 0 else "Closed"

        # 🎯 FIX: Check if an initial/placeholder Course row already exists for this plan (without batch)
        placeholder_course = Course.objects.filter(
            course_plan=plan_obj
        ).filter(
            models.Q(batch__isnull=True) | models.Q(batch="")
        ).filter(
            course_time__isnull=True
        ).first()

        if placeholder_course:
            # Update the existing plan course row
            admission_count_val = placeholder_course.admission_count or 0
            seats_left_val = max(0, total_seats_int - admission_count_val)
            status_val = "Open" if seats_left_val > 0 else "Closed"

            if user_org and not placeholder_course.organization_id:
                placeholder_course.organization = user_org

            placeholder_course.course_name = course_name_obj
            placeholder_course.course_time = timing_obj
            placeholder_course.batch = batch_name
            placeholder_course.trainer = trainer_str
            placeholder_course.days = days_str
            placeholder_course.total_seats = total_seats_int
            placeholder_course.seats_left = seats_left_val
            placeholder_course.status = status_val
            placeholder_course.starting_date = start_date
            placeholder_course.closing_date = closing_date
            placeholder_course.is_active = True
            placeholder_course.updated_by = user_name_str
            placeholder_course.save()
            batch_obj = placeholder_course
        else:
            # Create a new batch row (for 2nd, 3rd batches under the same plan)
            batch_obj = Course.objects.create(
                organization=user_org,
                course_name=course_name_obj,
                course_plan=plan_obj,
                course_time=timing_obj,
                batch=batch_name,
                trainer=trainer_str,
                days=days_str,
                total_seats=total_seats_int,
                admission_count=0,
                seats_left=seats_left_val,
                status=status_val,
                starting_date=start_date,
                closing_date=closing_date,
                is_active=True,
                created_by=user_name_str,
                updated_by=user_name_str
            )

        is_almost_full = (batch_obj.admission_count >= (batch_obj.total_seats - 2)) if batch_obj.total_seats > 0 else False

        return {
            "id": batch_obj.id,
            "name": batch_obj.batch,
            "plan": plan_obj.id,
            "plan_name": plan_obj.course_plan or "General" if plan_obj else "General",
            "days": batch_obj.days or "Mon–Fri",
            "time": timing_obj.course_time if timing_obj else time_str,
            "trainer": batch_obj.trainer or None,
            "filled_seats": batch_obj.admission_count,
            "total_seats": batch_obj.total_seats,
            "start_date": str(batch_obj.starting_date) if batch_obj.starting_date else None,
            "closing_date": str(batch_obj.closing_date) if batch_obj.closing_date else None,
            "note": "almost full" if is_almost_full else None
        }
    except (ValidationError, Exception) as e:
        if isinstance(e, ValidationError):
            raise e
        raise APIException(str(e))


def edit_batch_service(user, batch_id, name=None, plan=None, time=None, trainer=None, days=None, total_seats=None, start_date=None, closing_date=None, **kwargs):
    batch_obj = Course.objects.filter(id=batch_id).first()
    if not batch_obj:
        raise ValidationError("Batch not found.")

    filled_seats = batch_obj.admission_count or 0

    if total_seats is not None:
        if total_seats < filled_seats:
            raise ValidationError(f"Cannot be less than the {filled_seats} seats already filled.")
        batch_obj.total_seats = total_seats

    s_date = start_date or batch_obj.starting_date
    c_date = closing_date or batch_obj.closing_date
    if s_date and c_date and c_date < s_date:
        raise ValidationError("Closing date cannot be before starting date.")

    if start_date is not None:
        batch_obj.starting_date = start_date
    if closing_date is not None:
        batch_obj.closing_date = closing_date

    if name is not None:
        batch_obj.batch = name.strip().upper()

    if days is not None:
        batch_obj.days = days.strip()

    if plan is not None:
        plan_obj = CoursePlan.objects.filter(id=plan).first()
        if not plan_obj:
            raise APIException("Plan not found.")
        if plan_obj.course_name and batch_obj.course_name and plan_obj.course_name_id != batch_obj.course_name_id:
            raise APIException("This plan does not belong to this course.")
        batch_obj.course_plan = plan_obj

    if time is not None:
        time_str = time.strip()
        if time_str:
            timing_obj, _ = CourseTiming.objects.get_or_create(
                course_name=batch_obj.course_name,
                course_time=time_str,
                defaults={"is_active": True}
            )
            batch_obj.course_time = timing_obj
        else:
            batch_obj.course_time = None

    if batch_obj.course_time and batch_obj.course_plan:
        validate_batch_time_with_plan(batch_obj.course_time.course_time, batch_obj.course_plan)

    if trainer is not None:
        batch_obj.trainer = trainer.strip() or None

    user_name_str = get_user_name(user)
    batch_obj.updated_by = user_name_str

    # 🎯 Seats & Status calculation logic
    current_total = batch_obj.total_seats or 0
    batch_obj.seats_left = max(0, current_total - filled_seats)
    batch_obj.status = "Open" if batch_obj.seats_left > 0 else "Closed"

    batch_obj.save()

    is_almost_full = (filled_seats >= (current_total - 2)) if current_total > 0 else False

    return {
        "id": batch_obj.id,
        "name": batch_obj.batch or (batch_obj.course_time.course_time if batch_obj.course_time else f"Batch #{batch_obj.id}"),
        "plan": batch_obj.course_plan.id if batch_obj.course_plan else None,
        "plan_name": (batch_obj.course_plan.course_plan or "General") if batch_obj.course_plan else "General",
        "days": batch_obj.days or "Mon–Fri",
        "time": batch_obj.course_time.course_time if batch_obj.course_time else None,
        "trainer": batch_obj.trainer or None,
        "filled_seats": filled_seats,
        "total_seats": batch_obj.total_seats,
        "start_date": str(batch_obj.starting_date) if batch_obj.starting_date else None,
        "closing_date": str(batch_obj.closing_date) if batch_obj.closing_date else None,
        "note": "almost full" if is_almost_full else None
    }