"""Timestamps: one fixed-width UTC format for every time loci stores, so times sort correctly as text.

World times (when something was true) come from producers; one that names no time zone is read as UTC (a sensor's header clock
is zone-less, and a refusal would cost the whole look). Record times (when the store learned something) come from the store's
clock and never go backwards within a place."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from .errors import LociError

FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
ALLOWED = ["an aware datetime",
           "an ISO 8601 string, e.g. '2026-09-23T14:05:03Z' or '2026-09-23T16:05:03+02:00' (without a zone it is read as UTC)",
           "seconds since the Unix epoch (int or float)"]


def fmt(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(FORMAT)


def now() -> str:
    return fmt(datetime.now(UTC))


def parse(value: Any, where: str) -> str:
    """Any accepted time as the store's UTC text form. A time without a time zone is read as UTC."""
    if isinstance(value, bool):
        raise LociError("invalid_time", "a boolean is not a time", where=where, allowed=ALLOWED)
    try:
        return _parse(value, where)
    except (OverflowError, OSError, ValueError):
        raise LociError("invalid_time", f"{value!r} is not a time loci can store: not a number, or outside the years 1 to 9999 (seconds since the epoch, not "
                        "milliseconds?)", where=where,
                        allowed=["seconds since the Unix epoch, not milliseconds", *ALLOWED[:2]]) from None


def _parse(value: Any, where: str) -> str:
    """`parse`, before the calendar's own limits (a number or a zone that carries the date past year 1 or 9999) are refused."""
    if isinstance(value, (int, float)):
        return fmt(datetime.fromtimestamp(value, UTC))
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str):
        text = value.strip()
        text = text[:-1] + "+00:00" if text[-1:] in ("Z", "z") else text
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            raise LociError("invalid_time", f"cannot read {value!r} as a time", where=where, allowed=ALLOWED) from None
    else:
        raise LociError("invalid_time", f"a {type(value).__name__} is not a time", where=where, allowed=ALLOWED)
    return fmt(moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC))


def zoneless(value: Any) -> bool:
    """Whether `value` is an ISO 8601 text, or a datetime, that names no time zone (`parse` reads it as UTC)."""
    if isinstance(value, datetime):
        return value.tzinfo is None
    if not isinstance(value, str):
        return False
    text = value.strip()
    if text[-1:] in ("Z", "z"):
        return False
    try:
        return datetime.fromisoformat(text).tzinfo is None
    except ValueError:
        return False


def seconds(stamp: str) -> float:
    """A stored time as seconds since the Unix epoch."""
    return datetime.strptime(stamp, FORMAT).replace(tzinfo=UTC).timestamp()


def next_record_time(last: str | None) -> str:
    """Now, or one microsecond after `last` if the clock has not moved past it: record times only go forward."""
    current = now()
    if last is None or current > last:
        return current
    return fmt(datetime.strptime(last, FORMAT).replace(tzinfo=UTC) + timedelta(microseconds=1))
