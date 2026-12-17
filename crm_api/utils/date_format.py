from datetime import date, datetime
from zoneinfo import ZoneInfo
from django.utils import timezone

IST = ZoneInfo("Asia/Kolkata")

DATE_FORMAT_MAP = {
    "DD-MM-YYYY": "%d-%m-%Y",
    "MM-DD-YYYY": "%m-%d-%Y",
    "YYYY-MM-DD": "%Y-%m-%d",
    "YYYY/MM/DD": "%Y/%m/%d",
    "DD/MM/YYYY": "%d/%m/%Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD MMM YYYY": "%d %b %Y",
}


def _resolve_org(org):
    if org is not None:
        return org
    from adm.models import Organization
    return Organization.objects.first()


def format_org_date(value, org=None, default="-"):
    """Format a date/datetime using the organization's configured date_format."""
    if not value:
        return default
    org = _resolve_org(org)
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = value.astimezone(IST)
    elif not isinstance(value, date):
        return str(value)
    d_fmt = DATE_FORMAT_MAP.get(getattr(org, "date_format", None) or "DD-MM-YYYY", "%d-%m-%Y")
    return value.strftime(d_fmt)


def format_org_datetime(value, org=None, include_time=True, default="-"):
    """Format a datetime using the organization's configured date_format and time_format."""
    if not value:
        return default
    org = _resolve_org(org)
    if isinstance(value, datetime) and timezone.is_aware(value):
        value = value.astimezone(IST)
    d_fmt = DATE_FORMAT_MAP.get(getattr(org, "date_format", None) or "DD-MM-YYYY", "%d-%m-%Y")
    if not include_time or not isinstance(value, datetime):
        return value.strftime(d_fmt)
    t_fmt = "%H:%M" if getattr(org, "time_format", None) == "24h" else "%I:%M %p"
    return value.strftime(f"{d_fmt} {t_fmt}")
