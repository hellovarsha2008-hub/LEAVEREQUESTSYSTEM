"""
ds/linked_list.py
=================
Singly Linked List representing the Approval Chain for a Leave Request.

Why a Linked List fits here:
- Every leave request passes through a sequence of approval stages:
    - If duration <= 3 days:  [Advisor] -> None
    - If duration >  3 days:  [Advisor] -> [HOD] -> None
- Each stage is an `ApprovalNode` pointing to the `next` stage.
- Moving to the next approver is simply following `current = current.next` in O(1)
  time, and any new approval level (e.g., Principal for > 10 days) can be
  appended cleanly without changing the traversal logic.

Time Complexity:
- build_for_duration() : O(k) where k is number of stages (1 or 2, so O(1))
- current_stage()      : O(k) -> O(1)
- advance()            : O(k) -> O(1)
- to_list()            : O(k) -> O(1)
"""

from __future__ import annotations

from typing import Iterator, Optional


class ApprovalNode:
    """A single node (approval stage) in the ApprovalChain linked list."""

    def __init__(
        self,
        role: str,
        status: str = "Pending",
        approver_id: Optional[str] = None,
        remarks: str = "",
    ) -> None:
        self.role: str = role                  # "Advisor" or "HOD"
        self.status: str = status              # "Pending", "Approved", "Rejected"
        self.approver_id: Optional[str] = approver_id
        self.remarks: str = remarks
        self.next: Optional[ApprovalNode] = None

    def to_dict(self) -> dict[str, Optional[str]]:
        """Serialize node fields for UI display or debugging."""
        return {
            "role": self.role,
            "status": self.status,
            "approver_id": self.approver_id,
            "remarks": self.remarks,
        }

    def __repr__(self) -> str:
        return f"ApprovalNode(role={self.role!r}, status={self.status!r})"


class ApprovalChain:
    """Singly Linked List managing the Advisor -> (HOD if > 3 days) workflow."""

    def __init__(self, head: Optional[ApprovalNode] = None) -> None:
        self.head: Optional[ApprovalNode] = head

    @classmethod
    def build_for_duration(cls, num_days: int) -> ApprovalChain:
        """
        Create the two-stage approval chain:
        Class Incharge (Advisor) -> HOD -> None
        Time Complexity: O(1).
        """
        advisor_node = ApprovalNode(role="Advisor", status="Pending")
        hod_node = ApprovalNode(role="HOD", status="Pending")
        advisor_node.next = hod_node
        return cls(head=advisor_node)

    def append(self, node: ApprovalNode) -> None:
        """
        Append a new approval stage at the end of the linked list.
        Time Complexity: O(k) where k is the number of stages.
        """
        if self.head is None:
            self.head = node
            return
        curr = self.head
        while curr.next is not None:
            curr = curr.next
        curr.next = node

    def current_stage(self) -> Optional[ApprovalNode]:
        """
        Return the first node whose status is still 'Pending', or None if all
        stages are decided (or if an earlier stage rejected).
        Time Complexity: O(k).
        """
        curr = self.head
        while curr is not None:
            if curr.status == "Rejected":
                # Rejection stops the chain immediately; HOD is never reached.
                return None
            if curr.status == "Pending":
                return curr
            curr = curr.next
        return None

    def advance(
        self,
        decision: str,
        approver_id: str,
        remarks: str = "",
    ) -> Optional[ApprovalNode]:
        """
        Record a decision ('Approved' or 'Rejected') on the current pending
        stage and return the NEXT pending stage (or None if the chain is done).
        Raises ValueError if no pending stage exists or decision is invalid.
        Time Complexity: O(k).
        """
        if decision not in ("Approved", "Rejected"):
            raise ValueError("Decision must be 'Approved' or 'Rejected'.")

        stage = self.current_stage()
        if stage is None:
            raise ValueError("Approval chain has no pending stage left.")

        stage.status = decision
        stage.approver_id = approver_id
        stage.remarks = remarks

        if decision == "Rejected":
            return None
        return stage.next

    def final_status(self) -> str:
        """
        Derive overall chain status:
        - 'Rejected' if any stage is Rejected
        - 'Approved' if all stages are Approved
        - 'Pending' otherwise
        Time Complexity: O(k).
        """
        if self.head is None:
            return "Pending"
        curr = self.head
        all_approved = True
        while curr is not None:
            if curr.status == "Rejected":
                return "Rejected"
            if curr.status != "Approved":
                all_approved = False
            curr = curr.next
        return "Approved" if all_approved else "Pending"

    def to_list(self) -> list[dict[str, Optional[str]]]:
        """Return all stages in order as dicts. Time Complexity: O(k)."""
        return [node.to_dict() for node in self]

    def __iter__(self) -> Iterator[ApprovalNode]:
        curr = self.head
        while curr is not None:
            yield curr
            curr = curr.next

    def __len__(self) -> int:
        count = 0
        curr = self.head
        while curr is not None:
            count += 1
            curr = curr.next
        return count

    def __repr__(self) -> str:
        nodes = " -> ".join(f"{n.role}({n.status})" for n in self)
        return f"ApprovalChain({nodes} -> None)"
