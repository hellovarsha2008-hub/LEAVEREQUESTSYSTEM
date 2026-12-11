"""
algos/sorting.py
================
Hand-written sorting algorithms (Bubble Sort, Merge Sort, Quick Sort) plus
Python's built-in `sorted()` (Timsort) for comparison.

All functions return a NEW sorted list (they do not mutate the input list) and
accept a `key` function + `reverse` flag so the UI's "Sort by" menu can sort
by date (`from_date`), `status`, or `student_name` using any algorithm.
"""

from __future__ import annotations

import time
from typing import Any, Callable, TypeVar

T = TypeVar("T")


def _extract_field(item: Any, field: str) -> Any:
    """Read `field` from either a dict or an object/dataclass."""
    if isinstance(item, dict):
        return item.get(field, "")
    return getattr(item, field, "")


def make_leave_sort_key(sort_by: str) -> Callable[[Any], Any]:
    """
    Build a key function for sorting leave requests by:
    - 'date'         -> from_date (ISO 'YYYY-MM-DD' strings sort chronologically)
    - 'status'       -> status ('Pending', 'Approved', 'Rejected', 'Cancelled')
    - 'student_name' -> case-insensitive student_name
    - 'id'           -> request_id
    """
    if sort_by == "date":
        return lambda req: str(_extract_field(req, "from_date"))
    if sort_by == "status":
        return lambda req: str(_extract_field(req, "status")).lower()
    if sort_by == "student_name":
        return lambda req: str(_extract_field(req, "student_name")).lower()
    if sort_by == "id":
        return lambda req: str(_extract_field(req, "request_id"))
    raise ValueError(f"Unsupported sort_by field: {sort_by!r}")


def _should_come_before(a_val: Any, b_val: Any, reverse: bool) -> bool:
    """Helper to compare two key values respecting ascending/descending order."""
    return a_val > b_val if reverse else a_val < b_val


def bubble_sort(
    items: list[T],
    key: Callable[[T], Any] = lambda x: x,
    reverse: bool = False,
) -> list[T]:
    """
    Bubble Sort (implemented from scratch).

    Purpose:
    - Repeatedly step through the list, compare adjacent items, and swap them
      if they are in the wrong order. Includes an early-exit `swapped` flag.

    Time Complexity (Big-O):
    - Best Case   : O(n)     (when the list is already sorted)
    - Average Case: O(n^2)
    - Worst Case  : O(n^2)   (when the list is reverse-sorted)
    - Space       : O(n) for the output copy (O(1) extra working memory)

    Why it fits here:
    - Simple, visual, and great for small student leave histories (< 50 items)
      and for demonstrating O(n^2) vs O(n log n) behaviour in the viva.
    """
    arr = list(items)
    n = len(arr)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            left_key = key(arr[j])
            right_key = key(arr[j + 1])
            # Swap if right_key should come before left_key
            if _should_come_before(right_key, left_key, reverse):
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:
            # No swaps in this pass means the list is already sorted
            break
    return arr


def merge_sort(
    items: list[T],
    key: Callable[[T], Any] = lambda x: x,
    reverse: bool = False,
) -> list[T]:
    """
    Merge Sort (implemented from scratch using Divide and Conquer).

    Purpose:
    - Split the list into two halves recursively until each sub-list has
      0 or 1 element, then merge the sorted halves back together.

    Time Complexity (Big-O):
    - Best Case   : O(n log n)
    - Average Case: O(n log n)
    - Worst Case  : O(n log n)
    - Space       : O(n)

    Why it fits here:
    - Guaranteed O(n log n) performance even on worst-case inputs AND it is a
      *stable* sort (preserves original arrival order when two requests have
      the same date or status).
    """
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left_half = merge_sort(items[:mid], key=key, reverse=reverse)
    right_half = merge_sort(items[mid:], key=key, reverse=reverse)
    return _merge(left_half, right_half, key=key, reverse=reverse)


def _merge(
    left: list[T],
    right: list[T],
    key: Callable[[T], Any],
    reverse: bool,
) -> list[T]:
    """Merge two sorted lists while preserving stability."""
    merged: list[T] = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        left_key = key(left[i])
        right_key = key(right[j])
        # Use <= (not <) via `not _should_come_before(right, left)` for stability
        if not _should_come_before(right_key, left_key, reverse):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def quick_sort(
    items: list[T],
    key: Callable[[T], Any] = lambda x: x,
    reverse: bool = False,
) -> list[T]:
    """
    Quick Sort (implemented from scratch using 3-way partitioning).

    Purpose:
    - Pick the middle element as pivot and partition items into three buckets:
      `before` (strictly before pivot), `equal` (same key as pivot), and
      `after` (strictly after pivot), then recursively sort `before` and `after`.

    Time Complexity (Big-O):
    - Best Case   : O(n log n)
    - Average Case: O(n log n)
    - Worst Case  : O(n^2) (rare with middle-element pivot; 3-way partition also
                    handles many duplicate statuses like 'Pending' in O(n))
    - Space       : O(n) in this clean functional version (O(log n) call stack)

    Why it fits here:
    - Very fast in practice on large advisor/HOD request lists, and 3-way
      partitioning avoids slowing down when many requests share the same status.
    """
    if len(items) <= 1:
        return list(items)

    pivot_item = items[len(items) // 2]
    pivot_key = key(pivot_item)

    before: list[T] = []
    equal: list[T] = []
    after: list[T] = []

    for item in items:
        item_key = key(item)
        if item_key == pivot_key:
            equal.append(item)
        elif _should_come_before(item_key, pivot_key, reverse):
            before.append(item)
        else:
            after.append(item)

    return (
        quick_sort(before, key=key, reverse=reverse)
        + equal
        + quick_sort(after, key=key, reverse=reverse)
    )


def timsort_builtin(
    items: list[T],
    key: Callable[[T], Any] = lambda x: x,
    reverse: bool = False,
) -> list[T]:
    """
    Python Built-in `sorted()` (Timsort) for comparison.

    Purpose:
    - Hybrid of Merge Sort and Insertion Sort written in C inside CPython.

    Time Complexity (Big-O):
    - Best Case   : O(n)     (already sorted or nearly sorted runs)
    - Average Case: O(n log n)
    - Worst Case  : O(n log n)

    Why it fits here:
    - Serves as the production baseline to verify and benchmark our three
      hand-written sorting algorithms in unit tests and the DS Demo screen.
    """
    return sorted(items, key=key, reverse=reverse)


def compare_sorts(
    items: list[T],
    key: Callable[[T], Any] = lambda x: x,
    reverse: bool = False,
) -> dict[str, dict[str, Any]]:
    """
    Run Bubble Sort, Merge Sort, Quick Sort, and Built-in Timsort on `items`
    and return each algorithm's sorted result and elapsed time in milliseconds.
    """
    algorithms = {
        "bubble_sort": bubble_sort,
        "merge_sort": merge_sort,
        "quick_sort": quick_sort,
        "timsort_builtin": timsort_builtin,
    }
    report: dict[str, dict[str, Any]] = {}
    for name, fn in algorithms.items():
        start = time.perf_counter()
        result = fn(items, key=key, reverse=reverse)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        report[name] = {
            "result": result,
            "elapsed_ms": elapsed_ms,
        }
    return report
