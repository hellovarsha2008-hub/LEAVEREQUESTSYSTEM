"""
run_cli_demo.py
===============
Zero-dependency interactive terminal version of the College Leave Request
Processing & Approval System. Uses the exact same SQLite DB, LeaveService,
Data Structures, and Algorithms as the KivyMD mobile app.
"""

from __future__ import annotations

from pathlib import Path

from db.database import LeaveDatabase
from seed import seed_database
from services.leave_service import LeaveService, ValidationError


def print_ds_inspector(service: LeaveService) -> None:
    print("\n=== LIVE DATA STRUCTURES & ALGO INSPECTOR ===")
    print("1. Priority Heap (ADV001):")
    for rank, seq, req in service.advisor_priority_queues["ADV001"].to_debug_entries():
        print(f"   rank={rank} seq={seq} -> {req.request_id} ({req.leave_type}) {req.student_name}")

    print("2. FIFO Queue (ADV001):")
    for req in service.advisor_fifo_queues["ADV001"].to_list():
        print(f"   {req.request_id} ({req.leave_type}) {req.student_name}")

    snap = service.undo_redo.snapshot()
    print(f"3. Undo Stack: {[a.request_id for a in snap['undo']]}")
    print(f"   Redo Stack: {[a.request_id for a in snap['redo']]}")

    print("4. StudentBST In-Order:", [u.user_id for u in service.student_bst.inorder()])

    stats = service.get_dashboard_stats()
    print(f"5. Sweep-Line Peak Leave: {stats['peak_concurrent']} student(s) on {stats['peak_date']}")


def main() -> None:
    db = LeaveDatabase(Path(__file__).parent / "leave_app.db")
    seed_database(db)
    service = LeaveService(db)

    print("=== College Leave Request System (CLI Mode) ===")
    print("Demo Accounts (pw: pass123): STU001, STU002, STU003, ADV001, ADV002, HOD001")

    while True:
        uid = input("\nEnter Email/User ID (or 'reg' to register, 'ds' for DS Inspector, 'q' to quit): ").strip()
        if uid.lower() == "q":
            break
        if uid.lower() == "ds":
            print_ds_inspector(service)
            continue
        if uid.lower() == "reg":
            name = input("Full Name: ").strip()
            email = input("Email ID: ").strip()
            pw = input("Password: ").strip()
            role = input("Role (Student/Advisor/HOD) [Student]: ").strip() or "Student"
            try:
                u = service.register_user(name, email, pw, role=role)
                print(f"Registered! Now log in with {u.email}")
            except ValidationError as exc:
                print(f"[Error] {exc}")
            continue

        pw = input("Password: ").strip()
        try:
            user = service.authenticate(uid, pw)
        except ValidationError as exc:
            print(f"[Error] {exc}")
            continue

        print(f"\nLogged in as {user.name} ({user.role})")
        if user.role == "Student":
            while True:
                print(f"\n[Student] Balance: {user.casual_balance}/12")
                print("1. View History  2. Apply Leave  3. Cancel Pending  4. Sort Demo  5. Logout")
                ch = input("Choice: ").strip()
                if ch == "1":
                    for r in service.get_student_history(user.user_id):
                        print(f"  {r.request_id} | {r.leave_type} | {r.from_date}..{r.to_date} | Incharge: {r.class_incharge_name} | HOD: {r.hod_approval} | {r.status}")
                elif ch == "2":
                    lt = input("Type (Casual/Medical/On-Duty): ").strip()
                    inc = input("Class Incharge Name: ").strip()
                    fd = input("From (YYYY-MM-DD): ").strip()
                    td = input("To (YYYY-MM-DD): ").strip()
                    rs = input("Reason: ").strip()
                    try:
                        req = service.apply_leave(user.user_id, lt, fd, td, rs, class_incharge_name=inc)
                        print(f"Submitted {req.request_id} -> Class Incharge ({req.class_incharge_name}) -> HOD Approval")
                    except ValidationError as exc:
                        print(f"[Error] {exc}")
                elif ch == "3":
                    rid = input("Request ID to cancel: ").strip()
                    try:
                        service.cancel_leave(user.user_id, rid)
                        print(f"Cancelled {rid}")
                    except ValidationError as exc:
                        print(f"[Error] {exc}")
                elif ch == "4":
                    field = input("Sort by (date/status/student_name): ").strip()
                    try:
                        res = service.sort_requests(service.get_student_history(user.user_id), field)
                        for r in res:
                            print(f"  {r.request_id} | {r.from_date} | Incharge: {r.class_incharge_name} | HOD: {r.hod_approval} | {r.status}")
                    except (ValidationError, ValueError) as exc:
                        print(f"[Error] {exc}")
                elif ch == "5":
                    break
        else:
            while True:
                print(f"\n[{user.role}] 1. Pending Queue (Heap)  2. Approve/Reject  3. Undo  4. Redo  5. Stats  6. Logout")
                ch = input("Choice: ").strip()
                if ch == "1":
                    for r in service.get_pending_queue(user, use_priority=True):
                        warn = service.get_shortage_warning(r)
                        w_str = f" [! {warn}]" if warn else ""
                        print(f"  {r.request_id} | {r.leave_type} | {r.student_name} | Incharge: {r.class_incharge_name} | HOD: {r.hod_approval} | {r.from_date}..{r.to_date}{w_str}")
                elif ch == "2":
                    rid = input("Request ID: ").strip()
                    dec = input("Decision (Approved/Rejected): ").strip()
                    rem = input("Remarks: ").strip()
                    try:
                        updated = service.process_decision(user, rid, dec, rem)
                        print(f"Updated {updated.request_id} -> {updated.status} (Stage: {updated.current_stage})")
                    except ValidationError as exc:
                        print(f"[Error] {exc}")
                elif ch == "3":
                    try:
                        act = service.undo_last_decision()
                        print(f"Undid {act.decision} on {act.request_id}")
                    except ValidationError as exc:
                        print(f"[Error] {exc}")
                elif ch == "4":
                    try:
                        act = service.redo_last_decision()
                        print(f"Redid {act.decision} on {act.request_id}")
                    except ValidationError as exc:
                        print(f"[Error] {exc}")
                elif ch == "5":
                    print("Stats:", service.get_dashboard_stats())
                elif ch == "6":
                    break


if __name__ == "__main__":
    main()
