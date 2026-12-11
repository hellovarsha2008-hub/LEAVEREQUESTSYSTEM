"""
ds/heap.py
==========
Priority Queue implemented using Python's `heapq` (binary min-heap).

Purpose:
- Ensure urgent leaves (especially "Medical" leaves) jump ahead of normal
  "Casual" leaves in an Advisor's or HOD's review queue.

Priority Rules (lower number = higher priority in a min-heap):
- Medical : 1 (highest urgency)
- On-Duty : 2 (official college representation)
- Casual  : 3 (standard leave)

Why a sequence counter is included in the heap tuple:
- Python's `heapq` compares tuple elements left-to-right:
  `(priority_rank, sequence_number, item)`.
- If two requests have the SAME priority (e.g., two Medical requests),
  `sequence_number` breaks the tie in FIFO order AND prevents Python from trying
  to compare `item` objects directly (which would raise TypeError).

Time Complexity:
- push()    : O(log n)
- pop()     : O(log n)
- peek()    : O(1)
- to_list() : O(n log n) (returns sorted view without mutating the heap)
"""

from __future__ import annotations

import heapq
from typing import Callable, Generic, Optional, TypeVar

T = TypeVar("T")

# Lower integer = higher urgency in a min-heap
LEAVE_PRIORITY_MAP: dict[str, int] = {
    "Medical": 1,
    "On-Duty": 2,
    "Casual": 3,
}


class PriorityLeaveQueue(Generic[T]):
    """Min-heap Priority Queue where Medical leaves jump ahead of Casual ones."""

    def __init__(self) -> None:
        self._heap: list[tuple[int, int, T]] = []
        self._seq: int = 0  # Monotonic tie-breaker for FIFO within same priority

    @staticmethod
    def priority_for(leave_type: str, age_hours: float = 0.0) -> int:
        """
        Map leave_type string to numeric priority rank.
        Includes Priority Aging (Innovation): requests waiting >= 48 hours
        get boosted by 1 level (min rank 1) so Casual leaves never starve.
        Time Complexity: O(1).
        """
        base = LEAVE_PRIORITY_MAP.get(leave_type, 99)
        if age_hours >= 48.0 and base > 1:
            return base - 1
        return base

    def push(self, item: T, leave_type: str, age_hours: float = 0.0) -> None:
        """
        Insert a leave request into the min-heap based on its leave_type
        and waiting age (Priority Aging).
        Time Complexity: O(log n).
        """
        rank = self.priority_for(leave_type, age_hours=age_hours)
        self._seq += 1
        heapq.heappush(self._heap, (rank, self._seq, item))

    def pop(self) -> T:
        """
        Pop and return the highest-priority leave request.
        Raises IndexError if empty.
        Time Complexity: O(log n).
        """
        if self.is_empty():
            raise IndexError("Cannot pop from an empty priority queue.")
        _, _, item = heapq.heappop(self._heap)
        return item

    def peek(self) -> Optional[T]:
        """
        Return the highest-priority item without removing it, or None if empty.
        Time Complexity: O(1).
        """
        if self.is_empty():
            return None
        return self._heap[0][2]

    def remove_where(self, predicate: Callable[[T], bool]) -> int:
        """
        Remove any items matching `predicate` (e.g., cancelled requests) and
        re-heapify the remaining items in O(n) time.
        Returns the number of removed items.
        """
        before = len(self._heap)
        self._heap = [entry for entry in self._heap if not predicate(entry[2])]
        heapq.heapify(self._heap)
        return before - len(self._heap)

    def is_empty(self) -> bool:
        """Return True if the heap has no items. Time Complexity: O(1)."""
        return len(self._heap) == 0

    def size(self) -> int:
        """Return the number of items in the heap. Time Complexity: O(1)."""
        return len(self._heap)

    def clear(self) -> None:
        """Clear all items from the heap. Time Complexity: O(1)."""
        self._heap.clear()
        self._seq = 0

    def to_list(self) -> list[T]:
        """
        Return items in priority order (without mutating the heap) for UI & DS Demo.
        Time Complexity: O(n log n).
        """
        return [item for _, _, item in sorted(self._heap, key=lambda e: (e[0], e[1]))]

    def to_debug_entries(self) -> list[tuple[int, int, T]]:
        """
        Return raw `(priority_rank, seq, item)` tuples sorted by priority
        so the DS Demo screen can show exact heap priorities.
        Time Complexity: O(n log n).
        """
        return sorted(self._heap, key=lambda e: (e[0], e[1]))

    def __len__(self) -> int:
        return len(self._heap)

    def __repr__(self) -> str:
        return f"PriorityLeaveQueue(size={len(self._heap)})"
