"""
ds/stack.py
===========
Stack (LIFO - Last In, First Out) implemented using a Python list.

Used in two places in our college Leave App:
1. "Recently Viewed Requests" back-navigation stack (push when opening a card,
   pop when pressing Back).
2. Two-Stack Undo/Redo system (UndoRedoStacks) for Advisor/HOD approve/reject
   actions.

Time Complexity:
- push()  : O(1) amortized (list.append)
- pop()   : O(1) (list.pop)
- peek()  : O(1) (index -1)
- size()  : O(1) (len)
"""

from __future__ import annotations

from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class Stack(Generic[T]):
    """A beginner-friendly LIFO Stack backed by a Python list."""

    def __init__(self, max_size: Optional[int] = None) -> None:
        # Internal Python list; the end of the list is the "top" of the stack.
        self._items: list[T] = []
        self._max_size = max_size

    def push(self, item: T) -> None:
        """
        Push an item onto the top of the stack.
        If max_size is set and exceeded, drop the oldest item at index 0.
        Time Complexity: O(1) amortized (O(n) only if max_size trims index 0).
        """
        if self._max_size is not None and len(self._items) >= self._max_size:
            self._items.pop(0)
        self._items.append(item)

    def pop(self) -> T:
        """
        Remove and return the top item from the stack.
        Raises IndexError if the stack is empty.
        Time Complexity: O(1).
        """
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack.")
        return self._items.pop()

    def peek(self) -> Optional[T]:
        """
        Return the top item without removing it, or None if empty.
        Time Complexity: O(1).
        """
        if self.is_empty():
            return None
        return self._items[-1]

    def is_empty(self) -> bool:
        """Return True if the stack has no items. Time Complexity: O(1)."""
        return len(self._items) == 0

    def size(self) -> int:
        """Return the number of items on the stack. Time Complexity: O(1)."""
        return len(self._items)

    def clear(self) -> None:
        """Remove all items from the stack. Time Complexity: O(1)."""
        self._items.clear()

    def to_list(self) -> list[T]:
        """
        Return a shallow copy of items from bottom to top (useful for DS Demo UI).
        Time Complexity: O(n).
        """
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"Stack(top -> {list(reversed(self._items))})"


class UndoRedoStacks(Generic[T]):
    """
    Two-Stack Undo/Redo Manager.

    Why two stacks fit here:
    - When an Advisor or HOD approves/rejects a request, we push the action
      record onto `undo_stack` and clear `redo_stack`.
    - Pressing Undo pops the most recent action from `undo_stack` and pushes it
      onto `redo_stack` so it can be re-applied if the user changes their mind.
    - Every operation (record, undo, redo) runs in O(1) time.
    """

    def __init__(self) -> None:
        self.undo_stack: Stack[T] = Stack()
        self.redo_stack: Stack[T] = Stack()

    def record_action(self, action: T) -> None:
        """
        Record a new approver decision. Clears redo history because a new branch
        of actions has started.
        Time Complexity: O(1).
        """
        self.undo_stack.push(action)
        self.redo_stack.clear()

    def can_undo(self) -> bool:
        """Return True if there is at least one action to undo. O(1)."""
        return not self.undo_stack.is_empty()

    def can_redo(self) -> bool:
        """Return True if there is at least one action to redo. O(1)."""
        return not self.redo_stack.is_empty()

    def undo(self) -> T:
        """
        Pop the last action from undo_stack, move it to redo_stack, and return it.
        Raises IndexError if nothing to undo.
        Time Complexity: O(1).
        """
        if not self.can_undo():
            raise IndexError("Nothing to undo.")
        action = self.undo_stack.pop()
        self.redo_stack.push(action)
        return action

    def redo(self) -> T:
        """
        Pop the last undone action from redo_stack, move it back to undo_stack,
        and return it.
        Raises IndexError if nothing to redo.
        Time Complexity: O(1).
        """
        if not self.can_redo():
            raise IndexError("Nothing to redo.")
        action = self.redo_stack.pop()
        self.undo_stack.push(action)
        return action

    def clear(self) -> None:
        """Clear both undo and redo stacks. O(1)."""
        self.undo_stack.clear()
        self.redo_stack.clear()

    def snapshot(self) -> dict[str, list[T]]:
        """Return both stacks as lists for the live DS Demo screen. O(n)."""
        return {
            "undo": self.undo_stack.to_list(),
            "redo": self.redo_stack.to_list(),
        }
