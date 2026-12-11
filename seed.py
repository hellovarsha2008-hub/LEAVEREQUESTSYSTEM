"""
seed.py
=======
Seeds the SQLite database with sample college users and leave requests
(only if the database has no users yet).

Demo Credentials (password for all accounts: `pass123`):
- Students : STU001 (Aarav Sharma), STU002 (Meera Nair), STU003 (Kabir Verma)
- Advisors : ADV001 (Prof. Priya Menon), ADV002 (Prof. Rajesh Iyer)
- HOD      : HOD001 (Dr. Anand Krishnan)
"""

from __future__ import annotations

from datetime import date, timedelta

from db.database import LeaveDatabase
from models.entities import User, hash_password
from services.leave_service import LeaveService


def seed_database(db: LeaveDatabase) -> None:
    """Populate initial users and sample leave requests if DB is empty."""
    if db.count_users() > 0:
        return

    default_pw = hash_password("pass123")

    users = [
        # 1 HOD
        User(
            user_id="HOD001",
            name="Dr. Anand Krishnan",
            role="HOD",
            password_hash=default_pw,
            email="hod@college.edu",
            department="CSE",
            advisor_id=None,
            casual_balance=12,
        ),
        # 2 Class Advisors
        User(
            user_id="ADV001",
            name="Prof. Priya Menon",
            role="Advisor",
            password_hash=default_pw,
            email="priya.adv@college.edu",
            department="CSE",
            advisor_id=None,
            casual_balance=12,
        ),
        User(
            user_id="ADV002",
            name="Prof. Rajesh Iyer",
            role="Advisor",
            password_hash=default_pw,
            email="rajesh.adv@college.edu",
            department="CSE",
            advisor_id=None,
            casual_balance=12,
        ),
        # 3 Students
        User(
            user_id="STU001",
            name="Aarav Sharma",
            role="Student",
            password_hash=default_pw,
            email="aarav@college.edu",
            department="CSE",
            advisor_id="ADV001",
            casual_balance=12,
        ),
        User(
            user_id="STU002",
            name="Meera Nair",
            role="Student",
            password_hash=default_pw,
            email="meera@college.edu",
            department="CSE",
            advisor_id="ADV001",
            casual_balance=12,
        ),
        User(
            user_id="STU003",
            name="Kabir Verma",
            role="Student",
            password_hash=default_pw,
            email="kabir@college.edu",
            department="CSE",
            advisor_id="ADV002",
            casual_balance=12,
        ),
    ]

    for user in users:
        db.upsert_user(user)

    # Create sample leave requests relative to today so dates are always fresh
    service = LeaveService(db)
    today = date.today()

    def iso(offset_days: int) -> str:
        return (today + timedelta(days=offset_days)).isoformat()

    # 1. Casual 2-day request (Pending at ADV001)
    service.apply_leave(
        student_id="STU001",
        leave_type="Casual",
        from_date_str=iso(3),
        to_date_str=iso(4),
        reason="Sister's engagement ceremony",
        class_incharge_name="Prof. Priya Menon",
    )

    # 2. Medical 2-day request (Pending at ADV001 -> jumps ahead of Casual in heap!)
    service.apply_leave(
        student_id="STU002",
        leave_type="Medical",
        from_date_str=iso(2),
        to_date_str=iso(3),
        reason="High fever and doctor advised rest",
        class_incharge_name="Prof. Priya Menon",
    )

    # 3. 5-day On-Duty request (Class Incharge approved -> waiting for HOD001 approval)
    r3 = service.apply_leave(
        student_id="STU001",
        leave_type="On-Duty",
        from_date_str=iso(10),
        to_date_str=iso(14),
        reason="Smart India Hackathon National Finals",
        class_incharge_name="Prof. Priya Menon",
    )
    adv1 = service.users_by_id["ADV001"]
    service.process_decision(adv1, r3.request_id, "Approved", "Verified hackathon invite")
    service.undo_redo.clear()

    # 4. 2-day Casual request for STU003 -> approved by Class Incharge & HOD
    r4 = service.apply_leave(
        student_id="STU003",
        leave_type="Casual",
        from_date_str=iso(5),
        to_date_str=iso(6),
        reason="Family function out of town",
        class_incharge_name="Prof. Rajesh Iyer",
    )
    adv2 = service.users_by_id["ADV002"]
    hod1 = service.users_by_id["HOD001"]
    service.process_decision(adv2, r4.request_id, "Approved", "Forwarded by Class Incharge")
    service.process_decision(hod1, r4.request_id, "Approved", "Approved by HOD")
    service.undo_redo.clear()
