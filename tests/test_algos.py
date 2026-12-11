"""
tests/test_algos.py
===================
Unit tests for algos/ module:
- Sorting: bubble_sort, merge_sort, quick_sort vs timsort_builtin
- Searching: linear_search_by_status, binary_search_by_id, binary_search_by_date
- Overlap detection: has_date_overlap_set & has_date_overlap_intervals
"""

import unittest

from algos.overlap import has_date_overlap_intervals, has_date_overlap_set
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

SAMPLE_REQUESTS = [
    {
        "request_id": "REQ-003",
        "student_name": "Zara",
        "from_date": "2026-08-15",
        "to_date": "2026-08-16",
        "status": "Pending",
    },
    {
        "request_id": "REQ-001",
        "student_name": "Aarav",
        "from_date": "2026-08-10",
        "to_date": "2026-08-11",
        "status": "Approved",
    },
    {
        "request_id": "REQ-004",
        "student_name": "Meera",
        "from_date": "2026-08-10",
        "to_date": "2026-08-12",
        "status": "Pending",
    },
    {
        "request_id": "REQ-002",
        "student_name": "Kabir",
        "from_date": "2026-08-05",
        "to_date": "2026-08-05",
        "status": "Rejected",
    },
]


class TestSorting(unittest.TestCase):
    def test_all_sorts_match_builtin_across_fields(self) -> None:
        for field in ("date", "status", "student_name", "id"):
            for reverse in (False, True):
                key_fn = make_leave_sort_key(field)
                expected = [key_fn(r) for r in timsort_builtin(SAMPLE_REQUESTS, key=key_fn, reverse=reverse)]

                for algo in (bubble_sort, merge_sort, quick_sort):
                    actual = [key_fn(r) for r in algo(SAMPLE_REQUESTS, key=key_fn, reverse=reverse)]
                    self.assertEqual(actual, expected, f"Mismatch for {algo.__name__} on {field}")

    def test_compare_sorts_returns_all_four(self) -> None:
        report = compare_sorts(SAMPLE_REQUESTS, key=make_leave_sort_key("date"))
        self.assertEqual(
            set(report.keys()),
            {"bubble_sort", "merge_sort", "quick_sort", "timsort_builtin"},
        )
        for info in report.values():
            self.assertGreaterEqual(info["elapsed_ms"], 0.0)


class TestSearching(unittest.TestCase):
    def test_linear_search_by_status(self) -> None:
        pending = linear_search_by_status(SAMPLE_REQUESTS, "Pending")
        self.assertEqual(len(pending), 2)
        self.assertEqual({r["request_id"] for r in pending}, {"REQ-003", "REQ-004"})

    def test_binary_search_by_id(self) -> None:
        sorted_by_id = merge_sort(SAMPLE_REQUESTS, key=make_leave_sort_key("id"))
        found = binary_search_by_id(sorted_by_id, "REQ-003")
        self.assertIsNotNone(found)
        self.assertEqual(found["student_name"], "Zara")
        self.assertIsNone(binary_search_by_id(sorted_by_id, "REQ-999"))

    def test_binary_search_by_date(self) -> None:
        sorted_by_date = merge_sort(SAMPLE_REQUESTS, key=make_leave_sort_key("date"))
        matches = binary_search_by_date(sorted_by_date, "2026-08-10")
        self.assertEqual(len(matches), 2)
        self.assertEqual({r["request_id"] for r in matches}, {"REQ-001", "REQ-004"})
        self.assertEqual(binary_search_by_date(sorted_by_date, "2026-09-01"), [])


class TestOverlapDetection(unittest.TestCase):
    def setUp(self) -> None:
        self.existing = [
            {"request_id": "REQ-1", "from_date": "2026-08-10", "to_date": "2026-08-12", "status": "Approved"},
            {"request_id": "REQ-2", "from_date": "2026-08-20", "to_date": "2026-08-21", "status": "Rejected"},
            {"request_id": "REQ-3", "from_date": "2026-08-25", "to_date": "2026-08-26", "status": "Cancelled"},
        ]

    def test_overlap_detected_by_both_methods(self) -> None:
        for fn in (has_date_overlap_set, has_date_overlap_intervals):
            overlaps, conflict = fn("2026-08-12", "2026-08-14", self.existing)
            self.assertTrue(overlaps)
            self.assertEqual(conflict["request_id"], "REQ-1")

    def test_rejected_and_cancelled_do_not_block_reapply(self) -> None:
        for fn in (has_date_overlap_set, has_date_overlap_intervals):
            overlaps, conflict = fn("2026-08-20", "2026-08-26", self.existing)
            self.assertFalse(overlaps)
            self.assertIsNone(conflict)

    def test_invalid_range_raises_value_error(self) -> None:
        for fn in (has_date_overlap_set, has_date_overlap_intervals):
            with self.assertRaises(ValueError):
                fn("2026-08-15", "2026-08-10", self.existing)


if __name__ == "__main__":
    unittest.main()
