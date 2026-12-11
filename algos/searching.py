"""
algos/searching.py
==================
Hand-written searching algorithms:
1. Linear Search (`linear_search_by_status`) for filtering requests by status.
2. Binary Search (`binary_search_by_id`, `binary_search_by_date`) on sorted lists.
"""

from __future__ import annotations

from typing import Any, Optional, TypeVar

T = TypeVar("T")


def _get_field(item: Any, field: str) -> Any:
    """Read `field` from either a dict or an object/dataclass."""
    if isinstance(item, dict):
        return item.get(field)
    return getattr(item, field, None)


def linear_search_by_status(requests: list[T], target_status: str) -> list[T]:
    """
    Linear Search to filter leave requests by status.

    Purpose:
    - Scan through every request from start to end and collect all items whose
      `status` matches `target_status` (case-insensitive).

    Time Complexity (Big-O):
    - Best Case   : O(n) (must check every element to find all matches)
    - Average Case: O(n)
    - Worst Case  : O(n)

    Why it fits here:
    - The incoming list may be unsorted (e.g., in FIFO or heap order), and we
      want ALL matching requests (e.g., all 'Pending' requests), not just one.
    """
    target_norm = target_status.strip().lower()
    matches: list[T] = []
    for req in requests:
        status_val = str(_get_field(req, "status") or "").strip().lower()
        if status_val == target_norm:
            matches.append(req)
    return matches


def binary_search_by_id(
    sorted_requests: list[T],
    target_id: str,
) -> Optional[T]:
    """
    Binary Search to find a single leave request by its `request_id`.

    Precondition:
    - `sorted_requests` MUST be sorted in ascending order of `request_id`.

    Purpose:
    - Repeatedly halve the search interval [low, high] by comparing `target_id`
      with the middle element's `request_id`.

    Time Complexity (Big-O):
    - Best Case   : O(1) (target is at the middle)
    - Average Case: O(log n)
    - Worst Case  : O(log n)

    Why it fits here:
    - When looking up a specific request ID in a sorted archive of hundreds of
      semester requests, binary search cuts comparisons from n to log2(n).
    """
    low = 0
    high = len(sorted_requests) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_id = str(_get_field(sorted_requests[mid], "request_id") or "")
        if mid_id == target_id:
            return sorted_requests[mid]
        if mid_id < target_id:
            low = mid + 1
        else:
            high = mid - 1

    return None


def binary_search_by_date(
    sorted_requests: list[T],
    target_date: str,
) -> list[T]:
    """
    Binary Search to find all leave requests starting on `target_date` ('YYYY-MM-DD').

    Precondition:
    - `sorted_requests` MUST be sorted in ascending order of `from_date`.

    Purpose:
    - Use binary search to locate the leftmost index where `from_date >= target_date`,
      then scan forward while `from_date == target_date`.

    Time Complexity (Big-O):
    - Locating the first match: O(log n)
    - Collecting k matching requests on that date: O(k)
    - Overall: O(log n + k)

    Why it fits here:
    - Multiple students can apply for leave on the same date; lower-bound binary
      search jumps directly to that date in O(log n) without scanning earlier
      months.
    """
    n = len(sorted_requests)
    low = 0
    high = n - 1
    first_idx = -1

    # Lower-bound binary search for the first occurrence of target_date
    while low <= high:
        mid = (low + high) // 2
        mid_date = str(_get_field(sorted_requests[mid], "from_date") or "")
        if mid_date == target_date:
            first_idx = mid
            high = mid - 1  # Keep searching left to find the earliest match
        elif mid_date < target_date:
            low = mid + 1
        else:
            high = mid - 1

    if first_idx == -1:
        return []

    matches: list[T] = []
    idx = first_idx
    while idx < n and str(_get_field(sorted_requests[idx], "from_date") or "") == target_date:
        matches.append(sorted_requests[idx])
        idx += 1
    return matches
