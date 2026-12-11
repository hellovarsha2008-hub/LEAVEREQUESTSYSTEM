"""
tests/test_ds.py
================
Unit tests for ds/ module:
- Stack & UndoRedoStacks
- FIFOQueue
- PriorityLeaveQueue (Medical jumps ahead of Casual & On-Duty)
- ApprovalChain (Advisor -> None for <= 3 days, Advisor -> HOD -> None for > 3 days)
"""

import unittest

from ds.bst import StudentBST
from ds.heap import PriorityLeaveQueue
from ds.linked_list import ApprovalChain
from ds.queue import FIFOQueue
from ds.stack import Stack, UndoRedoStacks


class TestStackAndUndoRedo(unittest.TestCase):
    def test_stack_lifo_order(self) -> None:
        stack: Stack[str] = Stack()
        self.assertTrue(stack.is_empty())
        stack.push("REQ-001")
        stack.push("REQ-002")
        stack.push("REQ-003")

        self.assertEqual(stack.size(), 3)
        self.assertEqual(stack.peek(), "REQ-003")
        self.assertEqual(stack.pop(), "REQ-003")
        self.assertEqual(stack.pop(), "REQ-002")
        self.assertEqual(stack.pop(), "REQ-001")
        self.assertTrue(stack.is_empty())
        with self.assertRaises(IndexError):
            stack.pop()

    def test_stack_max_size(self) -> None:
        recent: Stack[str] = Stack(max_size=2)
        recent.push("A")
        recent.push("B")
        recent.push("C")  # Drops oldest ("A")
        self.assertEqual(recent.to_list(), ["B", "C"])

    def test_undo_redo_stacks(self) -> None:
        mgr: UndoRedoStacks[dict[str, str]] = UndoRedoStacks()
        self.assertFalse(mgr.can_undo())
        self.assertFalse(mgr.can_redo())

        act1 = {"request_id": "REQ-1", "decision": "Approved"}
        act2 = {"request_id": "REQ-2", "decision": "Rejected"}
        mgr.record_action(act1)
        mgr.record_action(act2)

        self.assertTrue(mgr.can_undo())
        undone = mgr.undo()
        self.assertEqual(undone, act2)
        self.assertTrue(mgr.can_redo())

        redone = mgr.redo()
        self.assertEqual(redone, act2)

        # Recording a new action after undo clears redo history
        mgr.undo()
        mgr.record_action({"request_id": "REQ-3", "decision": "Approved"})
        self.assertFalse(mgr.can_redo())


class TestFIFOQueue(unittest.TestCase):
    def test_fifo_order_and_remove(self) -> None:
        q: FIFOQueue[str] = FIFOQueue()
        q.enqueue("REQ-1")
        q.enqueue("REQ-2")
        q.enqueue("REQ-3")

        self.assertEqual(q.peek(), "REQ-1")
        self.assertEqual(q.dequeue(), "REQ-1")

        # Cancel REQ-2
        removed = q.remove_where(lambda item: item == "REQ-2")
        self.assertEqual(removed, 1)
        self.assertEqual(q.to_list(), ["REQ-3"])
        self.assertEqual(q.dequeue(), "REQ-3")
        self.assertTrue(q.is_empty())


class TestPriorityLeaveQueue(unittest.TestCase):
    def test_medical_jumps_ahead_of_casual(self) -> None:
        pq: PriorityLeaveQueue[dict[str, str]] = PriorityLeaveQueue()
        casual_1 = {"request_id": "REQ-1", "leave_type": "Casual"}
        on_duty = {"request_id": "REQ-2", "leave_type": "On-Duty"}
        medical_1 = {"request_id": "REQ-3", "leave_type": "Medical"}
        medical_2 = {"request_id": "REQ-4", "leave_type": "Medical"}

        pq.push(casual_1, "Casual")
        pq.push(on_duty, "On-Duty")
        pq.push(medical_1, "Medical")
        pq.push(medical_2, "Medical")

        # Medical arrives first (and preserves FIFO between medical_1 & medical_2)
        self.assertEqual(pq.pop()["request_id"], "REQ-3")
        self.assertEqual(pq.pop()["request_id"], "REQ-4")
        self.assertEqual(pq.pop()["request_id"], "REQ-2")
        self.assertEqual(pq.pop()["request_id"], "REQ-1")
        self.assertTrue(pq.is_empty())


class TestApprovalChain(unittest.TestCase):
    def test_short_leave_routes_advisor_then_hod(self) -> None:
        chain = ApprovalChain.build_for_duration(2)
        self.assertEqual(len(chain), 2)
        self.assertEqual(chain.current_stage().role, "Advisor")

        next_stage = chain.advance("Approved", approver_id="ADV01", remarks="OK")
        self.assertIsNotNone(next_stage)
        self.assertEqual(next_stage.role, "HOD")
        self.assertEqual(chain.final_status(), "Pending")

    def test_long_leave_routes_advisor_then_hod(self) -> None:
        chain = ApprovalChain.build_for_duration(5)
        self.assertEqual(len(chain), 2)
        self.assertEqual(chain.current_stage().role, "Advisor")

        next_stage = chain.advance("Approved", approver_id="ADV01", remarks="Forwarded")
        self.assertIsNotNone(next_stage)
        self.assertEqual(next_stage.role, "HOD")
        self.assertEqual(chain.final_status(), "Pending")

        end_stage = chain.advance("Approved", approver_id="HOD01", remarks="Granted")
        self.assertIsNone(end_stage)
        self.assertEqual(chain.final_status(), "Approved")

    def test_advisor_rejection_stops_before_hod(self) -> None:
        chain = ApprovalChain.build_for_duration(5)
        next_stage = chain.advance("Rejected", approver_id="ADV01", remarks="Exam week")
        self.assertIsNone(next_stage)
        self.assertIsNone(chain.current_stage())
        self.assertEqual(chain.final_status(), "Rejected")


class TestStudentBST(unittest.TestCase):
    def test_bst_insert_search_and_inorder(self) -> None:
        bst: StudentBST[str] = StudentBST()
        bst.insert("STU003", "Kabir")
        bst.insert("STU001", "Aarav")
        bst.insert("STU002", "Meera")

        self.assertEqual(bst.search("STU002"), "Meera")
        self.assertIsNone(bst.search("STU999"))
        self.assertEqual(bst.inorder(), ["Aarav", "Meera", "Kabir"])


if __name__ == "__main__":
    unittest.main()
