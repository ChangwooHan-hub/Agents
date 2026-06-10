from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


KST = ZoneInfo("Asia/Seoul")
UTC = timezone.utc


def telegram_epoch_to_utc(epoch_seconds: int) -> datetime:
    return datetime.fromtimestamp(epoch_seconds, tz=UTC)


def to_kst(value: datetime) -> datetime:
    return value.astimezone(KST)


def previous_kst_day(now: datetime | None = None) -> date:
    current = now.astimezone(KST) if now else datetime.now(KST)
    return current.date() - timedelta(days=1)


def kst_day_window(target: date) -> tuple[datetime, datetime]:
    start = datetime.combine(target, time.min, tzinfo=KST)
    end = start + timedelta(days=1)
    return start, end


def previous_noon_window(now: datetime | None = None) -> tuple[datetime, datetime]:
    current = now.astimezone(KST) if now else datetime.now(KST)
    end = datetime.combine(current.date(), time(hour=12), tzinfo=KST)
    start = end - timedelta(days=1)
    return start, end
