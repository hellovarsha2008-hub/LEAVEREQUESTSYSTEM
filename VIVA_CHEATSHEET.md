# Viva Cheat-Sheet: Data Structures & Algorithms

## Data Structures Used

| Data Structure | File | Real Job in App | Plain Example | Big-O |
| --- | --- | --- | --- | --- |
| **`dict` (Hash Map)** | `services/leave_service.py` | `users_by_id` & `requests_by_id` | Looking up `STU001` immediately without scanning all users | `O(1)` avg lookup |
| **`list` (Dynamic Array)** | `services/leave_service.py` | `student_histories[student_id]` | Storing Aarav's chronological leave applications | `O(1)` append, `O(n)` scan |
| **`Stack` (`list` LIFO)** | `ds/stack.py` | `recently_viewed` back-navigation & `UndoRedoStacks` | Undo pops last Approve/Reject from `undo_stack` and pushes to `redo_stack` | `O(1)` push/pop |
| **`FIFOQueue` (`collections.deque`)** | `ds/queue.py` | `advisor_fifo_queues`, `hod_fifo_queue` | First-come, first-served queue when Priority mode is toggled off | `O(1)` enqueue/dequeue |
| **`PriorityLeaveQueue` (`heapq`)** | `ds/heap.py` | `advisor_priority_queues`, `hod_priority_queue` | `Medical` (rank 1) jumps ahead of `On-Duty` (2) and `Casual` (3) | `O(log n)` push/pop, `O(1)` peek |
| **`set`** | `ds/set` + `algos/overlap.py` | `student_ids` & `expand_date_range()` | Checking if `10–12 Aug` overlaps `12–14 Aug` via `.isdisjoint()` | `O(1)` avg lookup |
| **`dataclass`** | `models/entities.py` | `User`, `LeaveRequest`, `DecisionAction` | Structured, type-safe records for DB & UI | `O(1)` field access |
| **`ApprovalChain` (Singly Linked List)** | `ds/linked_list.py` | `Advisor -> None` (`<=3d`) or `Advisor -> HOD -> None` (`>3d`) | `chain.advance()` moves `current` pointer to `HOD` after Advisor approves | `O(1)` advance |
| **`StudentBST` (Binary Search Tree)** | `ds/bst.py` | Fast student lookup & sorted traversal by `student_id` | Searching `STU002` or listing students in alphabetical ID order | `O(log n)` avg search, `O(n)` inorder |

---

## Algorithms Used

| Algorithm | File | Purpose in App | Big-O (Best / Avg / Worst) |
| --- | --- | --- | --- |
| **Bubble Sort** | `algos/sorting.py` | Sort requests by date, status, or student name (with early-exit flag) | `O(n)` / `O(n^2)` / `O(n^2)` |
| **Merge Sort** | `algos/sorting.py` | Stable divide-and-conquer sort for request lists & before Binary Search | `O(n log n)` / `O(n log n)` / `O(n log n)` |
| **Quick Sort (3-way)** | `algos/sorting.py` | Fast in-memory sort handling duplicate statuses cleanly | `O(n log n)` / `O(n log n)` / `O(n^2)` |
| **Timsort (`sorted()`)** | `algos/sorting.py` | Built-in Python baseline for benchmarking against our 3 sorts | `O(n)` / `O(n log n)` / `O(n log n)` |
| **Linear Search** | `algos/searching.py` | Filter requests by `status` (`Pending`, `Approved`, `Rejected`) | `O(n)` |
| **Binary Search** | `algos/searching.py` | Find exact request by `request_id` or all requests on a `from_date` | `O(log n)` |
| **Overlap Detection** | `algos/overlap.py` | Block overlapping leave dates using `set` intersection or sorted intervals | `O(D)` (set) / `O(n log n)` (intervals) |
| **Statistics Counting** | `services/leave_service.py` | HOD dashboard counts by status, leave type, and approved days using `Counter` | `O(n)` |
