"""
tests/test_service.py
=====================
End-to-end tests for SQLite persistence, validation, routing (<=3 vs >3 days),
priority heap ordering, two-stack undo/redo, and dashboard statistics.
"""

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from db.database import LeaveDatabase
from seed import seed_database
from services.leave_service import LeaveService, ValidationError


class TestLeaveServiceEndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_leave.db"
        self.db = LeaveDatabase(self.db_path)
        seed_database(self.db)
        self.service = LeaveService(self.db)
        self.today = date.today()

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def iso(self, offset: int) -> str:
        return (self.today + timedelta(days=offset)).isoformat()

    def test_medical_jumps_ahead_of_casual_in_advisor_queue(self) -> None:
        adv1 = self.service.users_by_id["ADV001"]
        pq = self.service.get_pending_queue(adv1, use_priority=True)
        self.assertGreaterEqual(len(pq), 2)
        self.assertEqual(pq[0].leave_type, "Medical")
        self.assertEqual(pq[1].leave_type, "Casual")

    def test_routing_incharge_then_hod_and_persistence(self) -> None:
        adv2 = self.service.users_by_id["ADV002"]
        hod = self.service.users_by_id["HOD001"]

        # Student types Class Incharge Name -> goes to Class Incharge, then HOD Approval
        req = self.service.apply_leave(
            "STU003",
            "Casual",
            self.iso(25),
            self.iso(29),
            "Family trip",
            class_incharge_name="Prof. Rajesh Iyer",
        )
        self.assertEqual(req.class_incharge_name, "Prof. Rajesh Iyer")
        self.assertEqual(req.hod_approval, "Pending")

        self.service.process_decision(adv2, req.request_id, "Approved", "Fwd to HOD")
        self.assertEqual(req.status, "Pending")
        self.assertEqual(req.current_stage, "HOD")
        self.assertEqual(req.hod_approval, "Pending")

        # HOD approves -> Final Approved & balance deducted (12 - 2 seeded - 5 = 5)
        self.service.process_decision(hod, req.request_id, "Approved", "Granted")
        self.assertEqual(req.status, "Approved")
        self.assertEqual(req.hod_approval, "Approved")
        self.assertEqual(self.service.users_by_id["STU003"].casual_balance, 5)

        # Reload fresh service from SQLite to verify persistence after restart
        reloaded = LeaveService(LeaveDatabase(self.db_path))
        self.assertEqual(reloaded.requests_by_id[req.request_id].status, "Approved")
        self.assertEqual(reloaded.requests_by_id[req.request_id].hod_approval, "Approved")
        self.assertEqual(reloaded.users_by_id["STU003"].casual_balance, 5)

    def test_undo_and_redo_restores_state_and_balance(self) -> None:
        adv1 = self.service.users_by_id["ADV001"]
        hod = self.service.users_by_id["HOD001"]
        stu1 = self.service.users_by_id["STU001"]
        initial_balance = stu1.casual_balance

        # Advisor + HOD approve STU001's seeded 2-day Casual request (LR-0001)
        self.service.process_decision(adv1, "LR-0001", "Approved", "OK")
        self.service.process_decision(hod, "LR-0001", "Approved", "HOD OK")
        self.assertEqual(self.service.requests_by_id["LR-0001"].status, "Approved")
        self.assertEqual(stu1.casual_balance, initial_balance - 2)

        # Undo HOD approval -> back to Pending at HOD & balance restored
        self.service.undo_last_decision()
        self.assertEqual(self.service.requests_by_id["LR-0001"].status, "Pending")
        self.assertEqual(self.service.requests_by_id["LR-0001"].hod_approval, "Pending")
        self.assertEqual(stu1.casual_balance, initial_balance)

        # Redo -> Approved again & balance deducted
        self.service.redo_last_decision()
        self.assertEqual(self.service.requests_by_id["LR-0001"].status, "Approved")
        self.assertEqual(self.service.requests_by_id["LR-0001"].hod_approval, "Approved")
        self.assertEqual(stu1.casual_balance, initial_balance - 2)

    def test_validation_edge_cases(self) -> None:
        # Wrong password
        with self.assertRaises(ValidationError):
            self.service.authenticate("STU001", "wrongpass")

        # Empty Class Incharge Name
        with self.assertRaises(ValidationError):
            self.service.apply_leave(
                "STU001", "Casual", self.iso(10), self.iso(11), "No incharge", class_incharge_name=""
            )

        # To-date before from-date
        with self.assertRaises(ValidationError):
            self.service.apply_leave(
                "STU001", "Casual", self.iso(10), self.iso(8), "Bad dates", class_incharge_name="Prof. Priya Menon"
            )

        # Past date
        with self.assertRaises(ValidationError):
            self.service.apply_leave(
                "STU001", "Casual", self.iso(-2), self.iso(-1), "Past", class_incharge_name="Prof. Priya Menon"
            )

        # Overlapping date (STU001 already has iso(3)..iso(4))
        with self.assertRaises(ValidationError):
            self.service.apply_leave(
                "STU001", "Medical", self.iso(4), self.iso(5), "Overlap", class_incharge_name="Prof. Priya Menon"
            )

        # Insufficient casual balance (13 days > 12)
        with self.assertRaises(ValidationError):
            self.service.apply_leave(
                "STU001", "Casual", self.iso(40), self.iso(52), "Too long", class_incharge_name="Prof. Priya Menon"
            )

        # Approving an already-decided request
        adv2 = self.service.users_by_id["ADV002"]
        with self.assertRaises(ValidationError):
            self.service.process_decision(adv2, "LR-0004", "Rejected", "Too late")

    def test_register_with_email_and_login(self) -> None:
        new_user = self.service.register_user(
            name="Diya Nair",
            email="diya@college.edu",
            password="mypassword",
            role="Student",
        )
        self.assertEqual(new_user.email, "diya@college.edu")

        # Duplicate email rejected
        with self.assertRaises(ValidationError):
            self.service.register_user("Other", "diya@college.edu", "pass123")

        # Login with registered email + password succeeds
        logged_in = self.service.authenticate("diya@college.edu", "mypassword")
        self.assertEqual(logged_in.user_id, new_user.user_id)

        # Persisted after DB reload
        reloaded = LeaveService(LeaveDatabase(self.db_path))
        self.assertEqual(reloaded.authenticate("diya@college.edu", "mypassword").name, "Diya Nair")


if __name__ == "__main__":
    unittest.main()
