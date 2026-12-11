"""
services/leave_service.py
=========================
Core business logic for the Leave Request Processing & Approval System.

Connects SQLite persistence with every required Data Structure & Algorithm:
- dict  : `users_by_id`, `requests_by_id` for O(1) lookup
- list  : `student_histories[student_id]` for each student's history
- set   : `student_ids` for unique student IDs + `has_date_overlap_set`
- Queue : `advisor_fifo_queues`, `hod_fifo_queue` (collections.deque)
- Heap  : `advisor_priority_queues`, `hod_priority_queue` (heapq)
- Stack : `undo_redo` (two stacks) + `recently_viewed` (back-navigation stack)
- Linked List : `ApprovalChain` (Advisor -> HOD if > 3 days)
- Algos : Bubble/Merge/Quick/Timsort sorting, Linear & Binary search, Counter stats
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from typing import Any, Optional

from algos.analytics import compute_peak_leave_periods, detect_class_shortage
from algos.overlap import has_date_overlap_set, parse_iso_date
from algos.searching import (
    binary_search_by_date,
    binary_search_by_id,
    linear_search_by_status,
)
from algos.sorting import (
    bubble_sort,
    make_leave_sort_key,
    merge_sort,
    quick_sort,
    timsort_builtin,
)
from db.database import LeaveDatabase
from ds.bst import StudentBST
from ds.heap import PriorityLeaveQueue
from ds.queue import FIFOQueue
from ds.stack import Stack, UndoRedoStacks
from models.entities import DecisionAction, LeaveRequest, User, hash_password

VALID_LEAVE_TYPES = ("Casual", "Medical", "On-Duty")


class ValidationError(Exception):
    """Raised when user input or workflow state fails validation."""


class LeaveService:
    """Central service managing users, leave requests, queues, stacks, and stats."""

    def __init__(self, db: LeaveDatabase) -> None:
        self.db = db

        # O(1) hash-map lookups
        self.users_by_id: dict[str, User] = {}
        self.users_by_email: dict[str, User] = {}
        self.requests_by_id: dict[str, LeaveRequest] = {}

        # Unique student IDs + Binary Search Tree by student_id
        self.student_ids: set[str] = set()
        self.student_bst: StudentBST[User] = StudentBST()

        # Per-student leave history (list)
        self.student_histories: dict[str, list[LeaveRequest]] = {}

        # Per-advisor and HOD FIFO & Priority queues
        self.advisor_fifo_queues: dict[str, FIFOQueue[LeaveRequest]] = {}
        self.advisor_priority_queues: dict[str, PriorityLeaveQueue[LeaveRequest]] = {}
        self.hod_fifo_queue: FIFOQueue[LeaveRequest] = FIFOQueue()
        self.hod_priority_queue: PriorityLeaveQueue[LeaveRequest] = PriorityLeaveQueue()

        # Two-stack Undo/Redo and Back-navigation stack
        self.undo_redo: UndoRedoStacks[DecisionAction] = UndoRedoStacks()
        self.recently_viewed: Stack[str] = Stack(max_size=20)

        self._request_counter = 0
        self.reload_from_db()

    def reload_from_db(self) -> None:
        """Load all users and leave requests from SQLite and rebuild all DS."""
        self.users_by_id.clear()
        self.users_by_email.clear()
        self.requests_by_id.clear()
        self.student_ids.clear()
        self.student_bst = StudentBST()
        self.student_histories.clear()
        self.advisor_fifo_queues.clear()
        self.advisor_priority_queues.clear()
        self.hod_fifo_queue.clear()
        self.hod_priority_queue.clear()

        for user in self.db.get_all_users():
            self.users_by_id[user.user_id] = user
            if user.email:
                self.users_by_email[user.email.strip().lower()] = user
            if user.role == "Student":
                self.student_ids.add(user.user_id)
                self.student_bst.insert(user.user_id, user)
                self.student_histories[user.user_id] = []
            elif user.role == "Advisor":
                self.advisor_fifo_queues[user.user_id] = FIFOQueue()
                self.advisor_priority_queues[user.user_id] = PriorityLeaveQueue()

        requests = self.db.get_all_leave_requests()
        self._request_counter = len(requests)

        for req in requests:
            if not req.class_incharge_name:
                adv = self.users_by_id.get(req.advisor_id)
                req.class_incharge_name = adv.name if adv else req.advisor_id
            req.rebuild_chain()
            self.requests_by_id[req.request_id] = req
            self.student_histories.setdefault(req.student_id, []).append(req)
            if req.status == "Pending":
                self._enqueue_pending(req)

    def _age_hours_for(self, req: LeaveRequest) -> float:
        """Compute how many hours a request has been waiting (for Priority Aging)."""
        if not req.created_at:
            return 0.0
        try:
            created_dt = datetime.strptime(req.created_at, "%Y-%m-%d %H:%M:%S")
            return max(0.0, (datetime.now() - created_dt).total_seconds() / 3600.0)
        except ValueError:
            return 0.0

    def _enqueue_pending(self, req: LeaveRequest) -> None:
        """Place a Pending request into the appropriate Advisor or HOD queues."""
        age_hours = self._age_hours_for(req)
        if req.current_stage == "Advisor":
            fifo = self.advisor_fifo_queues.setdefault(req.advisor_id, FIFOQueue())
            heap = self.advisor_priority_queues.setdefault(
                req.advisor_id, PriorityLeaveQueue()
            )
            fifo.enqueue(req)
            heap.push(req, req.leave_type, age_hours=age_hours)
        elif req.current_stage == "HOD":
            self.hod_fifo_queue.enqueue(req)
            self.hod_priority_queue.push(req, req.leave_type, age_hours=age_hours)

    def _remove_from_all_queues(self, request_id: str) -> None:
        """Remove a request from any Advisor/HOD FIFO or Priority queue."""
        pred = lambda r: r.request_id == request_id
        for q in self.advisor_fifo_queues.values():
            q.remove_where(pred)
        for pq in self.advisor_priority_queues.values():
            pq.remove_where(pred)
        self.hod_fifo_queue.remove_where(pred)
        self.hod_priority_queue.remove_where(pred)

    # ------------------------------------------------------------------
    # Registration & Authentication
    # ------------------------------------------------------------------
    def _next_user_id(self, role: str) -> str:
        prefix = {"Student": "STU", "Advisor": "ADV", "HOD": "HOD"}.get(role, "USR")
        num = 1
        while True:
            candidate = f"{prefix}{num:03d}"
            if candidate not in self.users_by_id:
                return candidate
            num += 1

    def register_user(
        self,
        name: str,
        email: str,
        password: str,
        role: str = "Student",
        department: str = "CSE",
        advisor_id: str = "ADV001",
    ) -> User:
        """Register a new user using their Email ID and Password."""
        name_clean = name.strip()
        email_clean = email.strip().lower()
        dept_clean = department.strip() or "CSE"

        if not name_clean or not email_clean or not password:
            raise ValidationError("Name, Email ID, and Password are required.")
        if "@" not in email_clean or "." not in email_clean.split("@")[-1]:
            raise ValidationError("Please enter a valid Email ID (e.g. name@college.edu).")
        if len(password) < 4:
            raise ValidationError("Password must be at least 4 characters long.")
        if role not in ("Student", "Advisor", "HOD"):
            raise ValidationError("Role must be Student, Advisor, or HOD.")
        if email_clean in self.users_by_email:
            raise ValidationError(f"Email '{email_clean}' is already registered.")

        user = User(
            user_id=self._next_user_id(role),
            name=name_clean,
            role=role,
            password_hash=hash_password(password),
            email=email_clean,
            department=dept_clean,
            advisor_id=advisor_id if role == "Student" else None,
            casual_balance=12,
        )
        self.db.upsert_user(user)
        self.users_by_id[user.user_id] = user
        self.users_by_email[email_clean] = user
        if user.role == "Student":
            self.student_ids.add(user.user_id)
            self.student_bst.insert(user.user_id, user)
            self.student_histories[user.user_id] = []
        elif user.role == "Advisor":
            self.advisor_fifo_queues[user.user_id] = FIFOQueue()
            self.advisor_priority_queues[user.user_id] = PriorityLeaveQueue()
        return user

    def authenticate(self, identifier: str, password: str) -> User:
        """Authenticate user by Email ID (or User ID) and password."""
        ident = identifier.strip()
        if not ident or not password:
            raise ValidationError("Please enter both Email ID and Password.")

        user = self.users_by_email.get(ident.lower()) or self.users_by_id.get(ident.upper())
        if user is None:
            raise ValidationError(f"Account '{ident}' not found. Please register first.")
        if not user.verify_password(password):
            raise ValidationError("Incorrect password. Please try again.")
        return user

    # ------------------------------------------------------------------
    # Student Actions
    # ------------------------------------------------------------------
    def _next_request_id(self) -> str:
        self._request_counter += 1
        while True:
            candidate = f"LR-{self._request_counter:04d}"
            if candidate not in self.requests_by_id:
                return candidate
            self._request_counter += 1

    def apply_leave(
        self,
        student_id: str,
        leave_type: str,
        from_date_str: str,
        to_date_str: str,
        reason: str,
        class_incharge_name: str = "",
        allow_past_dates: bool = False,
    ) -> LeaveRequest:
        """
        Validate and submit a new leave request for a student.
        Student types their Class Incharge Name; request goes to Class Incharge
        (Advisor) first, then to HOD for HOD approval.
        """
        student = self.users_by_id.get(student_id)
        if student is None or student.role != "Student":
            raise ValidationError("Only registered students can apply for leave.")

        if leave_type not in VALID_LEAVE_TYPES:
            raise ValidationError(f"Leave type must be one of {VALID_LEAVE_TYPES}.")

        incharge_clean = class_incharge_name.strip()
        reason_clean = reason.strip()
        if not incharge_clean or not from_date_str.strip() or not to_date_str.strip() or not reason_clean:
            raise ValidationError(
                "All fields (Class Incharge Name, From Date, To Date, Reason) are required."
            )

        try:
            start = parse_iso_date(from_date_str)
            end = parse_iso_date(to_date_str)
        except ValueError:
            raise ValidationError("Dates must be in YYYY-MM-DD format.")

        if end < start:
            raise ValidationError("To-date cannot be before from-date.")

        if not allow_past_dates and start < date.today():
            raise ValidationError("Cannot apply for leave on past dates.")

        num_days = (end - start).days + 1

        if leave_type == "Casual" and num_days > student.casual_balance:
            raise ValidationError(
                f"Insufficient Casual leave balance: requested {num_days} day(s), "
                f"available {student.casual_balance} day(s)."
            )

        history = self.student_histories.get(student_id, [])
        overlaps, conflict = has_date_overlap_set(from_date_str, to_date_str, history)
        if overlaps and conflict is not None:
            raise ValidationError(
                f"Overlapping leave detected with {conflict.request_id} "
                f"({conflict.from_date} to {conflict.to_date}, {conflict.status})."
            )

        # Match typed Class Incharge name to an Advisor if possible, else student's default
        advisor_id = student.advisor_id or "ADV001"
        for u in self.users_by_id.values():
            if u.role == "Advisor" and incharge_clean.lower() in u.name.lower():
                advisor_id = u.user_id
                break

        req = LeaveRequest(
            request_id=self._next_request_id(),
            student_id=student.user_id,
            student_name=student.name,
            advisor_id=advisor_id,
            class_incharge_name=incharge_clean,
            hod_approval="Pending",
            leave_type=leave_type,
            from_date=start.isoformat(),
            to_date=end.isoformat(),
            num_days=num_days,
            reason=reason_clean,
            status="Pending",
            current_stage="Advisor",
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
        req.rebuild_chain()

        self.db.insert_leave_request(req)
        self.requests_by_id[req.request_id] = req
        self.student_histories.setdefault(student_id, []).append(req)
        self._enqueue_pending(req)
        return req

    def cancel_leave(self, student_id: str, request_id: str) -> LeaveRequest:
        """Allow a student to cancel their own Pending leave request."""
        req = self.requests_by_id.get(request_id)
        if req is None:
            raise ValidationError(f"Request '{request_id}' not found.")
        if req.student_id != student_id:
            raise ValidationError("You can only cancel your own leave requests.")
        if req.status != "Pending":
            raise ValidationError(
                f"Cannot cancel request {request_id}: already {req.status}."
            )

        req.status = "Cancelled"
        req.current_stage = "Done"
        req.rebuild_chain()
        self.db.update_leave_request(req)
        self._remove_from_all_queues(req.request_id)
        return req

    def get_student_history(self, student_id: str) -> list[LeaveRequest]:
        """Return a copy of the student's leave history list."""
        return list(self.student_histories.get(student_id, []))

    # ------------------------------------------------------------------
    # Advisor & HOD Queues + Approval Workflow
    # ------------------------------------------------------------------
    def get_pending_queue(
        self,
        approver: User,
        use_priority: bool = True,
    ) -> list[LeaveRequest]:
        """
        Return pending requests for an Advisor or HOD.
        - `use_priority=True`  -> PriorityLeaveQueue (Medical jumps ahead!)
        - `use_priority=False` -> FIFOQueue (strict arrival order)
        """
        if approver.role == "Advisor":
            if use_priority:
                pq = self.advisor_priority_queues.get(approver.user_id)
                return pq.to_list() if pq else []
            fq = self.advisor_fifo_queues.get(approver.user_id)
            return fq.to_list() if fq else []

        if approver.role == "HOD":
            return (
                self.hod_priority_queue.to_list()
                if use_priority
                else self.hod_fifo_queue.to_list()
            )
        return []

    def process_decision(
        self,
        approver: User,
        request_id: str,
        decision: str,
        remarks: str = "",
    ) -> LeaveRequest:
        """
        Approve or Reject a pending request at the current stage (Advisor or HOD).
        Records a DecisionAction onto UndoRedoStacks so it can be undone/redone.
        """
        if decision not in ("Approved", "Rejected"):
            raise ValidationError("Decision must be 'Approved' or 'Rejected'.")

        req = self.requests_by_id.get(request_id)
        if req is None:
            raise ValidationError(f"Request '{request_id}' not found.")
        if req.status != "Pending":
            raise ValidationError(
                f"Request {request_id} is already {req.status} and cannot be decided again."
            )
        if req.current_stage != approver.role:
            raise ValidationError(
                f"Request {request_id} is at '{req.current_stage}' stage, not '{approver.role}'."
            )

        prev_status = req.status
        prev_stage = req.current_stage
        prev_hod_approval = req.hod_approval
        prev_adv_remarks = req.advisor_remarks
        prev_hod_remarks = req.hod_remarks

        remarks_clean = remarks.strip()
        if approver.role == "Advisor":
            req.advisor_remarks = remarks_clean
        else:
            req.hod_remarks = remarks_clean

        chain = req.rebuild_chain()
        next_node = chain.advance(decision, approver.user_id, remarks_clean)
        self._remove_from_all_queues(req.request_id)

        balance_deducted = 0
        if decision == "Rejected":
            req.status = "Rejected"
            req.current_stage = "Done"
            if approver.role == "HOD":
                req.hod_approval = "Rejected"
            else:
                req.hod_approval = "Not Reached"
        elif next_node is not None:
            # Leave > 3 days: Advisor approved -> forward to HOD
            req.status = "Pending"
            req.current_stage = next_node.role  # "HOD"
            req.hod_approval = "Pending"
            self._enqueue_pending(req)
        else:
            # Final approval!
            req.status = "Approved"
            req.current_stage = "Done"
            if approver.role == "HOD":
                req.hod_approval = "Approved"
            if req.leave_type == "Casual":
                student = self.users_by_id[req.student_id]
                student.casual_balance = max(0, student.casual_balance - req.num_days)
                self.db.update_user_balance(student.user_id, student.casual_balance)
                balance_deducted = req.num_days

        req.rebuild_chain()
        self.db.update_leave_request(req)

        self.undo_redo.record_action(
            DecisionAction(
                request_id=req.request_id,
                approver_id=approver.user_id,
                approver_role=approver.role,
                decision=decision,
                remarks=remarks_clean,
                prev_status=prev_status,
                prev_stage=prev_stage,
                prev_hod_approval=prev_hod_approval,
                prev_advisor_remarks=prev_adv_remarks,
                prev_hod_remarks=prev_hod_remarks,
                new_status=req.status,
                new_stage=req.current_stage,
                new_hod_approval=req.hod_approval,
                new_advisor_remarks=req.advisor_remarks,
                new_hod_remarks=req.hod_remarks,
                balance_deducted=balance_deducted,
            )
        )
        return req

    def undo_last_decision(self) -> DecisionAction:
        """Undo the most recent approve/reject action using the Undo stack."""
        if not self.undo_redo.can_undo():
            raise ValidationError("Nothing to undo.")

        action = self.undo_redo.undo()
        req = self.requests_by_id[action.request_id]
        self._remove_from_all_queues(req.request_id)

        req.status = action.prev_status
        req.current_stage = action.prev_stage
        req.hod_approval = action.prev_hod_approval
        req.advisor_remarks = action.prev_advisor_remarks
        req.hod_remarks = action.prev_hod_remarks
        req.rebuild_chain()

        if action.balance_deducted > 0:
            student = self.users_by_id[req.student_id]
            student.casual_balance += action.balance_deducted
            self.db.update_user_balance(student.user_id, student.casual_balance)

        self.db.update_leave_request(req)
        if req.status == "Pending":
            self._enqueue_pending(req)
        return action

    def redo_last_decision(self) -> DecisionAction:
        """Redo the most recently undone action using the Redo stack."""
        if not self.undo_redo.can_redo():
            raise ValidationError("Nothing to redo.")

        action = self.undo_redo.redo()
        req = self.requests_by_id[action.request_id]
        self._remove_from_all_queues(req.request_id)

        req.status = action.new_status
        req.current_stage = action.new_stage
        req.hod_approval = action.new_hod_approval
        req.advisor_remarks = action.new_advisor_remarks
        req.hod_remarks = action.new_hod_remarks
        req.rebuild_chain()

        if action.balance_deducted > 0:
            student = self.users_by_id[req.student_id]
            student.casual_balance = max(0, student.casual_balance - action.balance_deducted)
            self.db.update_user_balance(student.user_id, student.casual_balance)

        self.db.update_leave_request(req)
        if req.status == "Pending":
            self._enqueue_pending(req)
        return action

    # ------------------------------------------------------------------
    # Recently Viewed Stack (Back-Navigation)
    # ------------------------------------------------------------------
    def record_viewed(self, request_id: str) -> None:
        self.recently_viewed.push(request_id)

    def pop_recently_viewed(self) -> Optional[str]:
        if self.recently_viewed.is_empty():
            return None
        return self.recently_viewed.pop()

    # ------------------------------------------------------------------
    # Sorting, Searching & Dashboard Statistics
    # ------------------------------------------------------------------
    def sort_requests(
        self,
        requests: list[LeaveRequest],
        sort_by: str = "date",
        algorithm: str = "merge_sort",
        reverse: bool = False,
    ) -> list[LeaveRequest]:
        """Sort requests using one of the 3 hand-written sorts or built-in Timsort."""
        key_fn = make_leave_sort_key(sort_by)
        if algorithm == "bubble_sort":
            return bubble_sort(requests, key=key_fn, reverse=reverse)
        if algorithm == "merge_sort":
            return merge_sort(requests, key=key_fn, reverse=reverse)
        if algorithm == "quick_sort":
            return quick_sort(requests, key=key_fn, reverse=reverse)
        if algorithm == "timsort_builtin":
            return timsort_builtin(requests, key=key_fn, reverse=reverse)
        raise ValidationError(f"Unknown sorting algorithm: {algorithm}")

    def filter_by_status(
        self, requests: list[LeaveRequest], status: str
    ) -> list[LeaveRequest]:
        if status == "All":
            return list(requests)
        return linear_search_by_status(requests, status)

    def find_by_id_binary(self, request_id: str) -> Optional[LeaveRequest]:
        all_reqs = list(self.requests_by_id.values())
        sorted_reqs = merge_sort(all_reqs, key=make_leave_sort_key("id"))
        return binary_search_by_id(sorted_reqs, request_id)

    def find_by_date_binary(self, target_date: str) -> list[LeaveRequest]:
        all_reqs = list(self.requests_by_id.values())
        sorted_reqs = merge_sort(all_reqs, key=make_leave_sort_key("date"))
        return binary_search_by_date(sorted_reqs, target_date)

    def get_dashboard_stats(self) -> dict[str, Any]:
        """
        Compute statistics for the HOD dashboard using dict & Counter.
        Time Complexity: O(n) single pass over all requests.
        """
        all_reqs = list(self.requests_by_id.values())
        status_counts: Counter[str] = Counter()
        type_counts: Counter[str] = Counter()
        stage_counts: Counter[str] = Counter()
        total_approved_days = 0

        for req in all_reqs:
            status_counts[req.status] += 1
            type_counts[req.leave_type] += 1
            if req.status == "Pending":
                stage_counts[req.current_stage] += 1
            elif req.status == "Approved":
                total_approved_days += req.num_days

        max_concurrent, peak_date, _ = compute_peak_leave_periods(all_reqs)

        return {
            "total_requests": len(all_reqs),
            "total_students": len(self.student_ids),
            "total_approved_days": total_approved_days,
            "by_status": dict(status_counts),
            "by_type": dict(type_counts),
            "pending_by_stage": dict(stage_counts),
            "peak_concurrent": max_concurrent,
            "peak_date": peak_date,
        }

    def get_shortage_warning(self, req: LeaveRequest, threshold: int = 2) -> str:
        """Return a warning string if multiple students overlap on `req` dates."""
        all_reqs = list(self.requests_by_id.values())
        is_shortage, count = detect_class_shortage(
            req.from_date, req.to_date, all_reqs, threshold=threshold
        )
        if is_shortage:
            return f"Class Shortage Alert: {count} students on leave in this window"
        return ""
