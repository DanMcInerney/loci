"""Timestamps, as loci's `stamps` writes them (one fixed-width UTC text form): the functions a mission package needs, copied so that
loci_bench never imports loci, and the two a run's world clock needs (`wall_clock`, `moment`). A time without a time zone is refused:
it is ambiguous."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from .errors import BenchError

FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
ALLOWED = ["an aware datetime",
           "an ISO 8601 string with a time zone, e.g. '2026-09-23T14:05:03Z' or '2026-09-23T16:05:03+02:00'",
           "seconds since the Unix epoch (int or float)"]


def fmt(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(FORMAT)


def parse(value: Any, where: str) -> str:
    """Any accepted time as the UTC text form. A time without a time zone is refused."""
    if isinstance(value, bool):
        raise BenchError("invalid_time", "a boolean is not a time", where=where, allowed=ALLOWED)
    try:
        return _parse(value, where)
    except (OverflowError, OSError, ValueError):
        raise BenchError("invalid_time", f"{value!r} is not a time the bench can read: not a number, or outside the years 1 to 9999 (seconds since the "
                         "epoch, not milliseconds?)", where=where,
                         allowed=["seconds since the Unix epoch, not milliseconds", *ALLOWED[:2]]) from None


def _parse(value: Any, where: str) -> str:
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
            raise BenchError("invalid_time", f"cannot read {value!r} as a time", where=where, allowed=ALLOWED) from None
    else:
        raise BenchError("invalid_time", f"a {type(value).__name__} is not a time", where=where, allowed=ALLOWED)
    if moment.tzinfo is None:
        raise BenchError("invalid_time", f"{value!r} has no time zone, so it is ambiguous", where=where, allowed=ALLOWED)
    return fmt(moment)


def seconds(stamp: str) -> float:
    """A stored time as seconds since the Unix epoch."""
    return datetime.strptime(stamp, FORMAT).replace(tzinfo=UTC).timestamp()


def moment(value: Any, where: str) -> datetime:
    """Any accepted time as an aware UTC datetime, exact to the microsecond (sums and differences of times stay exact)."""
    return datetime.strptime(parse(value, where), FORMAT).replace(tzinfo=UTC)


def wall_clock() -> str:
    """The wall clock now, to the second, as ISO text: what a run anchors its world's clock to (field_entry.prepare)."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
