"""
algos/__init__.py
=================
Hand-written Algorithms package for the Leave Request Processing & Approval System.

Exports:
- Sorting: bubble_sort, merge_sort, quick_sort, timsort_builtin, compare_sorts
- Searching: linear_search_by_status, binary_search_by_id, binary_search_by_date
- Overlap Detection: has_date_overlap_set, has_date_overlap_intervals, expand_date_range
"""

from algos.overlap import (
    expand_date_range,
    has_date_overlap_intervals,
    has_date_overlap_set,
)
from algos.searching import (
    binary_search_by_date,
    binary_search_by_id,
    linear_search_by_status,
)
from algos.sorting import (
    bubble_sort,
    compare_sorts,
    make_leave_sort_key,
    merge_sort,
    quick_sort,
    timsort_builtin,
)

__all__ = [
    "bubble_sort",
    "merge_sort",
    "quick_sort",
    "timsort_builtin",
    "compare_sorts",
    "make_leave_sort_key",
    "linear_search_by_status",
    "binary_search_by_id",
    "binary_search_by_date",
    "expand_date_range",
    "has_date_overlap_set",
    "has_date_overlap_intervals",
]
