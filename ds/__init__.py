"""
ds/__init__.py
==============
Custom Data Structures package for the Leave Request Processing & Approval System.

Exports:
- Stack, UndoRedoStacks (LIFO stacks for navigation & undo/redo)
- FIFOQueue (collections.deque wrapper for fair arrival-order processing)
- PriorityLeaveQueue (heapq min-heap so Medical leaves jump ahead of Casual ones)
- ApprovalNode, ApprovalChain (singly linked list for Advisor -> HOD routing)
"""

from ds.bst import BSTNode, StudentBST
from ds.heap import PriorityLeaveQueue
from ds.linked_list import ApprovalChain, ApprovalNode
from ds.queue import FIFOQueue
from ds.stack import Stack, UndoRedoStacks

__all__ = [
    "BSTNode",
    "StudentBST",
    "Stack",
    "UndoRedoStacks",
    "FIFOQueue",
    "PriorityLeaveQueue",
    "ApprovalNode",
    "ApprovalChain",
]
