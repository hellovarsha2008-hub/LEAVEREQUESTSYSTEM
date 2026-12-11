"""
algos/analytics.py
==================
Innovation Module: Sweep-Line Daily Leave Load & Class Shortage Detection.

Purpose:
- Help Advisors and HODs spot "mass leave" days (e.g., before exams or
  festivals) when multiple students in the same department request leave on
  overlapping dates.

Algorithm (Sweep-Line / Event Sorting):
1. For each active ('Pending' or 'Approved') request `[from_date, to_date]`,
   emit two events:
   - `(from_date, +1)` (one more student on leave)
   - `(to_date + 1 day, -1)` (student returns)
2. Sort events chronologically in O(n log n) and sweep left-to-right to track
   running headcount and peak leave days.

Time Complexity (Big-O):
- O(n log n) for n requests (independent of how many days each leave spans!).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

from algos.overlap import IGNORED_STATUSES, parse_iso_date


def _get_field(item: Any, field: str) -> Any:
    if isinstance(item, dict):
        return item.get(field)
    return getattr(item, field, None)


def compute_peak_leave_periods(
    requests: list[Any],
) -> tuple[int, Optional[str], list[tuple[str, int]]]:
    """
    Sweep-Line algorithm to find the maximum concurrent students on leave
    and all peak dates.

    Returns:
        (max_concurrent, peak_start_date_iso, [(date_iso, count), ...])
    """
    events: list[tuple[date, int]] = []
    for req in requests:
        status = str(_get_field(req, "status") or "")
        if status in IGNORED_STATUSES:
            continue
        start = parse_iso_date(str(_get_field(req, "from_date") or ""))
        end = parse_iso_date(str(_get_field(req, "to_date") or ""))
        events.append((start, 1))
        events.append((end + timedelta(days=1), -1))

    if not events:
        return 0, None, []

    # Sort by date; on the same day process -1 (returning) before +1 (leaving)
    events.sort(key=lambda e: (e[0], e[1]))

    current = 0
    max_concurrent = 0
    peak_date: Optional[str] = None
    timeline: list[tuple[str, int]] = []

    idx = 0
    while idx < len(events):
        day = events[idx][0]
        while idx < len(events) and events[idx][0] == day:
            current += events[idx][1]
            idx += 1
        timeline.append((day.isoformat(), current))
        if current > max_concurrent:
            max_concurrent = current
            peak_date = day.isoformat()

    return max_concurrent, peak_date, timeline


def detect_class_shortage(
    from_date: str,
    to_date: str,
    all_requests: list[Any],
    threshold: int = 2,
) -> tuple[bool, int]:
    """
    Check how many students are concurrently on leave during [from_date, to_date].
    Returns `(is_shortage, max_concurrent_in_window)`.
    """
    win_start = parse_iso_date(from_date)
    win_end = parse_iso_date(to_date)

    overlapping_reqs: list[Any] = []
    for req in all_requests:
        status = str(_get_field(req, "status") or "")
        if status in IGNORED_STATUSES:
            continue
        r_start = parse_iso_date(str(_get_field(req, "from_date") or ""))
        r_end = parse_iso_date(str(_get_field(req, "to_date") or ""))
        if r_start <= win_end and win_start <= r_end:
            overlapping_reqs.append(req)

    max_concurrent, _, _ = compute_peak_leave_periods(overlapping_reqs)
    return max_concurrent >= threshold, max_concurrent
