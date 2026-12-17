# Daily task: 7 days-ku mela aana permanent loss leads-a DeletedDataLog-la backup panni soft-delete pannum
import json
import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.forms.models import model_to_dict
from django.utils import timezone
from huey import crontab
from huey.contrib.djhuey import periodic_task

from telecalling.models import (
    CallDetails,
    DeletedDataLog,
    FollowUp,
    LossLeadDetail,
    PaymentInfo,
)

logger = logging.getLogger(__name__)


def archive_single_lead(loss):
    """Backup a permanent loss lead and its related records, then soft-delete it atomically."""
    lead = loss.lead

    last_call = CallDetails.objects.filter(lead=lead).select_related("telecaller").order_by("-called_at", "-id").first()
    last_telecaller_obj = (last_call.telecaller if last_call and last_call.telecaller else lead.assigned_to)

    backup_payload = {
        "lead": model_to_dict(lead),
        "last_telecaller_id": last_telecaller_obj.id if last_telecaller_obj else None,
        "last_telecaller_name": (
            getattr(last_telecaller_obj, "first_name", None) or getattr(last_telecaller_obj, "username", None)
        ) if last_telecaller_obj else None,
        "loss_detail": model_to_dict(loss),
        "calls": list(CallDetails.objects.filter(lead=lead).values()),
        "payments": list(PaymentInfo.objects.filter(lead=lead).values()),
        "followups": list(FollowUp.objects.filter(lead=lead).values()),
    }
    json_safe_payload = json.loads(json.dumps(backup_payload, default=str))

    with transaction.atomic():
        DeletedDataLog.objects.create(
            table_name="telecalling_lead",
            row_id=lead.id,
            data=json_safe_payload,
            deleted_by=None,
        )
        lead.delete()


@periodic_task(crontab(minute="0", hour="0"))
def cleanup_old_permanent_loss_leads():
    """Archive and soft-delete permanent loss leads older than 7 days."""
    cutoff = timezone.now() - timedelta(days=7)
    old_losses = LossLeadDetail.objects.filter(
        Q(follow_up_days__isnull=True) | Q(follow_up_days=0),
        created_at__lt=cutoff,
    ).select_related("lead")

    archived_count = 0
    for loss in old_losses.iterator():
        if not loss.lead:
            continue
        try:
            archive_single_lead(loss)
            archived_count += 1
        except Exception:
            logger.exception("Archive failed for lead %s", loss.lead_id)

    logger.info("Archived %s permanent loss leads", archived_count)
    return archived_count
