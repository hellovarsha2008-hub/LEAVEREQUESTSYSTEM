"""
tests/test_innovation.py
========================
Unit tests for our two DS Innovations:
1. Priority Aging in PriorityLeaveQueue (prevents starvation of Casual leaves)
2. Sweep-Line Class Shortage Detection (flags dates with >= threshold leaves)
"""

import unittest

from algos.analytics import compute_peak_leave_periods, detect_class_shortage
from ds.heap import PriorityLeaveQueue


class TestPriorityAging(unittest.TestCase):
    def test_aged_casual_boosts_to_on_duty_level(self) -> None:
        pq: PriorityLeaveQueue[str] = PriorityLeaveQueue()
        pq.push("NEW_CASUAL", "Casual", age_hours=1.0)     # rank 3
        pq.push("AGED_CASUAL", "Casual", age_hours=50.0)   # boosted to rank 2!
        self.assertEqual(pq.pop(), "AGED_CASUAL")
        self.assertEqual(pq.pop(), "NEW_CASUAL")


class TestSweepLineAnalytics(unittest.TestCase):
    def test_peak_leave_and_class_shortage(self) -> None:
        reqs = [
            {"from_date": "2026-09-10", "to_date": "2026-09-12", "status": "Approved"},
            {"from_date": "2026-09-11", "to_date": "2026-09-13", "status": "Pending"},
            {"from_date": "2026-09-20", "to_date": "2026-09-21", "status": "Rejected"},
        ]
        max_conc, peak_date, _ = compute_peak_leave_periods(reqs)
        self.assertEqual(max_conc, 2)
        self.assertEqual(peak_date, "2026-09-11")

        shortage, count = detect_class_shortage("2026-09-11", "2026-09-11", reqs, threshold=2)
        self.assertTrue(shortage)
        self.assertEqual(count, 2)


if __name__ == "__main__":
    unittest.main()
