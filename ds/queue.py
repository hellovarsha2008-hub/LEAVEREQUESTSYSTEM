"""
ds/queue.py
===========
FIFO Queue (First In, First Out) implemented using `collections.deque`.

Why `collections.deque` instead of a plain Python list?
- A plain list's `pop(0)` takes O(n) time because every remaining element must
  shift left by one slot.
- `collections.deque` is implemented as a doubly-linked block structure, so both
  `append()` (enqueue) and `popleft()` (dequeue) are O(1) time.

Where it is used in our app:
- Each Advisor and HOD has a FIFO pending queue so normal requests are reviewed
  fairly in the exact order they arrived.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class FIFOQueue(Generic[T]):
    """A beginner-friendly FIFO Queue backed by collections.deque."""

    def __init__(self) -> None:
        self._items: deque[T] = deque()

    def enqueue(self, item: T) -> None:
        """
        Add an item to the back (tail) of the queue.
        Time Complexity: O(1).
        """
        self._items.append(item)

    def dequeue(self) -> T:
        """
        Remove and return the item at the front (head) of the queue.
        Raises IndexError if the queue is empty.
        Time Complexity: O(1).
        """
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty queue.")
        return self._items.popleft()

    def peek(self) -> Optional[T]:
        """
        Return the front item without removing it, or None if empty.
        Time Complexity: O(1).
        """
        if self.is_empty():
            return None
        return self._items[0]

    def remove_where(self, predicate: Callable[[T], bool]) -> int:
        """
        Remove all items matching `predicate` (e.g., when a student cancels a
        pending request) while preserving FIFO order of remaining items.
        Returns the count of removed items.
        Time Complexity: O(n).
        """
        original_len = len(self._items)
        self._items = deque(item for item in self._items if not predicate(item))
        return original_len - len(self._items)

    def is_empty(self) -> bool:
        """Return True if the queue has no items. Time Complexity: O(1)."""
        return len(self._items) == 0

    def size(self) -> int:
        """Return the number of items in the queue. Time Complexity: O(1)."""
        return len(self._items)

    def clear(self) -> None:
        """Remove all items from the queue. Time Complexity: O(1)."""
        self._items.clear()

    def to_list(self) -> list[T]:
        """
        Return a list copy from front to back (for UI rendering & DS Demo).
        Time Complexity: O(n).
        """
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"FIFOQueue(front -> {list(self._items)})"
