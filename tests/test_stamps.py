"""Timestamps (stamps.py): the one place a time is read, so the one place a time that no calendar holds is refused.
Expected values are written by hand from the calendar (year 9999 ends at Unix second 253402300799), never read back from the code."""
from __future__ import annotations

import pytest

from loci import stamps
from loci.errors import LociError


@pytest.mark.parametrize("value", [1e30, -1e30, float("inf"), float("nan"), 253402300800,        # the first second of year 10000
                                   10**400,                                                       # an integer no float holds
                                   "0001-01-01T00:00:00+05:00",                                   # before year 1, once the zone is taken off
                                   "9999-12-31T23:59:59-05:00"],                                  # past year 9999, once it is
                         ids=["1e30", "-1e30", "inf", "nan", "year-10000", "huge-int", "before-year-1", "past-year-9999"])
def test_a_time_no_calendar_holds_is_refused_as_invalid_time_saying_where_and_what_is_allowed(value):
    """Contract: `parse` raises LociError('invalid_time') for every value it cannot store, with the caller's `where` and what is
    allowed. Regression: a clock of 1e30 (or a zone that carried the date past year 9999) leaked OverflowError, which no surface
    answered as a refusal: a feed message with it ended the mission's stream."""
    with pytest.raises(LociError) as error:
        stamps.parse(value, "frames[2].clock")
    assert error.value.code == "invalid_time" and error.value.where == "frames[2].clock"
    assert any("Unix epoch" in allowed for allowed in error.value.allowed) and any("ISO 8601" in allowed for allowed in error.value.allowed)


def test_a_time_the_calendar_holds_is_still_read():
    assert stamps.parse(1_772_438_400, "t") == "2026-03-02T08:00:00.000000Z"
    assert stamps.parse("2026-03-02T10:00:00+02:00", "t") == "2026-03-02T08:00:00.000000Z"
