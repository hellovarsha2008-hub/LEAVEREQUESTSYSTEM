"""
algos/overlap.py
================
Leave Date Overlap Detection using two classic approaches:
1. Set-based day expansion (`has_date_overlap_set`) — O(D) lookup using a Python `set`.
2. Sorted interval check (`has_date_overlap_intervals`) — O(n log n) without expanding days.

Both ignore requests whose status is 'Rejected' or 'Cancelled', because a student
should be allowed to re-apply for dates from a cancelled or rejected request.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

IGNORED_STATUSES = {"Rejected", "Cancelled"}


def _get_field(item: Any, field: str) -> Any:
    """Read `field` from either a dict or an object/dataclass."""
    if isinstance(item, dict):
        return item.get(field)
    return getattr(item, field, None)


def parse_iso_date(date_str: str) -> date:
    """Parse an ISO date string ('YYYY-MM-DD') into a `datetime.date`."""
    return date.fromisoformat(date_str.strip())


def expand_date_range(from_date: str, to_date: str) -> set[date]:
    """
    Expand an inclusive date range [from_date, to_date] into a `set` of `date` objects.

    Time Complexity (Big-O):
    - O(d) where d is the number of days in the range.
    """
    start = parse_iso_date(from_date)
    end = parse_iso_date(to_date)
    if end < start:
        raise ValueError("to_date cannot be before from_date.")

    days: set[date] = set()
    curr = start
    while curr <= end:
        days.add(curr)
        curr += timedelta(days=1)
    return days


def has_date_overlap_set(
    new_from: str,
    new_to: str,
    existing_requests: list[Any],
) -> tuple[bool, Optional[Any]]:
    """
    Set-Based Overlap Detection.

    Purpose:
    - Build a `set` of all dates already covered by the student's active
      ('Pending' or 'Approved') requests, then check if any date in the new
      request intersects that set.

    Time Complexity (Big-O):
    - O(D_existing + D_new) where D_existing is total active leave days and
      D_new is the requested days. Set membership lookup is O(1) average.

    Why it fits here:
    - College leaves are short (1-15 days), so expanding into a `set` is very
      fast, crystal clear, and directly demonstrates Python `set` intersection.
    """
    new_days = expand_date_range(new_from, new_to)

    for req in existing_requests:
        status = str(_get_field(req, "status") or "")
        if status in IGNORED_STATUSES:
            continue

        req_from = str(_get_field(req, "from_date") or "")
        req_to = str(_get_field(req, "to_date") or "")
        existing_days = expand_date_range(req_from, req_to)

        # `isdisjoint` returns False if there is at least one shared date
        if not new_days.isdisjoint(existing_days):
            return True, req

    return False, None


def has_date_overlap_intervals(
    new_from: str,
    new_to: str,
    existing_requests: list[Any],
) -> tuple[bool, Optional[Any]]:
    """
    Sorted-Interval Overlap Detection.

    Purpose:
    - Sort active existing intervals by `from_date` and check the standard
      closed-interval overlap condition:
          start_A <= end_B  AND  start_B <= end_A

    Time Complexity (Big-O):
    - O(n log n) for sorting n existing requests + O(n) scan.
    - Space: O(n).

    Why it fits here:
    - Works in O(1) per interval regardless of how many days are in a range
      (even multi-year spans), complementing the set-based approach.
    """
    new_start = parse_iso_date(new_from)
    new_end = parse_iso_date(new_to)
    if new_end < new_start:
        raise ValueError("to_date cannot be before from_date.")

    active_intervals: list[tuple[date, date, Any]] = []
    for req in existing_requests:
        status = str(_get_field(req, "status") or "")
        if status in IGNORED_STATUSES:
            continue
        req_start = parse_iso_date(str(_get_field(req, "from_date") or ""))
        req_end = parse_iso_date(str(_get_field(req, "to_date") or ""))
        active_intervals.append((req_start, req_end, req))

    # Sort intervals by start date
    active_intervals.sort(key=lambda item: item[0])

    for req_start, req_end, req in active_intervals:
        # Because intervals are sorted by start date, once req_start > new_end,
        # no later interval can overlap [new_start, new_end].
        if req_start > new_end:
            break
        if new_start <= req_end and req_start <= new_end:
            return True, req

    return False, None
