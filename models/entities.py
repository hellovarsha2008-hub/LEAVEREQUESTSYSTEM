"""
models/entities.py
==================
Dataclass models for the Leave Request Processing & Approval System.

Models:
- User           : Student, Class Advisor, or HOD
- LeaveRequest   : A single leave application + its ApprovalChain linked list
- DecisionAction : Snapshot used by UndoRedoStacks (two-stack undo/redo)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Optional

from ds.linked_list import ApprovalChain, ApprovalNode


def hash_password(plain_password: str) -> str:
    """Return a SHA-256 hex digest for simple, dependency-free password hashing."""
    return hashlib.sha256(plain_password.encode("utf-8")).hexdigest()


@dataclass
class User:
    """Represents a college user (Student, Advisor, or HOD)."""

    user_id: str
    name: str
    role: str                    # "Student", "Advisor", or "HOD"
    password_hash: str
    email: str = ""
    department: str = "CSE"
    advisor_id: Optional[str] = None
    casual_balance: int = 12     # 12 casual leaves per semester

    def verify_password(self, plain_password: str) -> bool:
        """Check whether `plain_password` matches this user's stored hash."""
        return self.password_hash == hash_password(plain_password)


@dataclass
class LeaveRequest:
    """Represents a student's leave application."""

    request_id: str
    student_id: str
    student_name: str
    advisor_id: str
    leave_type: str              # "Casual", "Medical", or "On-Duty"
    from_date: str               # ISO "YYYY-MM-DD"
    to_date: str                 # ISO "YYYY-MM-DD"
    num_days: int
    reason: str
    class_incharge_name: str = ""
    hod_approval: str = "Not Required"  # "Not Required", "Pending", "Approved", "Rejected"
    status: str = "Pending"      # "Pending", "Approved", "Rejected", "Cancelled"
    current_stage: str = "Advisor"  # "Advisor", "HOD", or "Done"
    advisor_remarks: str = ""
    hod_remarks: str = ""
    created_at: str = ""
    approval_chain: Optional[ApprovalChain] = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.approval_chain is None:
            self.approval_chain = self.rebuild_chain()

    def rebuild_chain(self) -> ApprovalChain:
        """
        Reconstruct the ApprovalChain singly linked list (Advisor -> HOD) from
        the persisted status, current_stage, and remarks fields.
        """
        advisor_node = ApprovalNode(role="Advisor", remarks=self.advisor_remarks)
        hod_node = ApprovalNode(role="HOD", remarks=self.hod_remarks)
        advisor_node.next = hod_node

        if self.status == "Approved":
            advisor_node.status = "Approved"
            hod_node.status = "Approved"
        elif self.status == "Rejected":
            if self.hod_approval == "Rejected" or self.hod_remarks or self.current_stage == "HOD":
                advisor_node.status = "Approved"
                hod_node.status = "Rejected"
            else:
                advisor_node.status = "Rejected"
                hod_node.status = "Skipped"
        elif self.status == "Cancelled":
            advisor_node.status = "Cancelled"
            hod_node.status = "Cancelled"
        else:
            if self.current_stage == "HOD":
                advisor_node.status = "Approved"
                hod_node.status = "Pending"
            else:
                advisor_node.status = "Pending"
                hod_node.status = "Pending"

        self.approval_chain = ApprovalChain(head=advisor_node)
        return self.approval_chain


@dataclass
class DecisionAction:
    """
    Captures everything needed to undo or redo an Advisor/HOD approve/reject
    action in O(1) time via UndoRedoStacks.
    """

    request_id: str
    approver_id: str
    approver_role: str
    decision: str
    remarks: str
    prev_status: str
    prev_stage: str
    prev_hod_approval: str
    prev_advisor_remarks: str
    prev_hod_remarks: str
    new_status: str
    new_stage: str
    new_hod_approval: str
    new_advisor_remarks: str
    new_hod_remarks: str
    balance_deducted: int = 0
