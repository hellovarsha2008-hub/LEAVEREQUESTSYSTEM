"""
ds/bst.py
=========
Binary Search Tree (BST) keyed by `student_id` for fast lookup and
alphabetically sorted student traversal.

Time Complexity (Big-O):
- insert()          : O(log n) average, O(n) worst (skewed)
- search()          : O(log n) average, O(n) worst
- inorder_students(): O(n) (returns students sorted by student_id)
"""

from __future__ import annotations

from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class BSTNode(Generic[T]):
    """A node in the Binary Search Tree."""

    def __init__(self, key: str, value: T) -> None:
        self.key: str = key
        self.value: T = value
        self.left: Optional[BSTNode[T]] = None
        self.right: Optional[BSTNode[T]] = None


class StudentBST(Generic[T]):
    """Binary Search Tree for O(log n) average lookup by student_id."""

    def __init__(self) -> None:
        self.root: Optional[BSTNode[T]] = None

    def insert(self, key: str, value: T) -> None:
        """Insert or update a (student_id, user) pair in the BST."""
        if self.root is None:
            self.root = BSTNode(key, value)
            return

        curr = self.root
        while True:
            if key == curr.key:
                curr.value = value
                return
            if key < curr.key:
                if curr.left is None:
                    curr.left = BSTNode(key, value)
                    return
                curr = curr.left
            else:
                if curr.right is None:
                    curr.right = BSTNode(key, value)
                    return
                curr = curr.right

    def search(self, key: str) -> Optional[T]:
        """Search for a student_id in the BST. Returns value or None."""
        curr = self.root
        while curr is not None:
            if key == curr.key:
                return curr.value
            if key < curr.key:
                curr = curr.left
            else:
                curr = curr.right
        return None

    def inorder(self) -> list[T]:
        """Return all values in sorted key (student_id) order. O(n)."""
        result: list[T] = []
        self._inorder_visit(self.root, result)
        return result

    def _inorder_visit(self, node: Optional[BSTNode[T]], out: list[T]) -> None:
        if node is None:
            return
        self._inorder_visit(node.left, out)
        out.append(node.value)
        self._inorder_visit(node.right, out)
