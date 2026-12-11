# Mini Project Record Content (RIT DS Template)

Ready-to-paste content matching **Rajesh Sir RIT DS - Mini Project Record Template.pdf**.

---

## 3. Abstract

College leave approvals often rely on manual paper forms or unorganized messages, causing delayed urgent medical approvals, overlapping leave dates, and poor tracking of casual leave balances. To solve this, we built the **Leave Request Processing and Approval System**, an Android mobile application developed in Python using Kivy, KivyMD, and SQLite. The system prioritizes **Python Data Structures** as its core engine: a **Priority Queue (`heapq` min-heap)** ensures Medical leaves jump ahead of Casual requests, a **FIFO Queue (`collections.deque`)** maintains fair arrival order, a **Singly Linked List** routes requests (`Advisor -> HOD` for leaves longer than 3 days), **Two Stacks (`list`)** power O(1) Undo/Redo and back-navigation, **Sets** detect overlapping leave dates, and a **Binary Search Tree & Dictionaries** enable fast student and request lookups. Hand-written Bubble, Merge, and Quick Sort plus Linear and Binary Search power the UI, persisted across restarts in SQLite.

---

## 4. Requirements

| Category | Specification |
| --- | --- |
| **Hardware** | Intel i5 (or equivalent) processor, 8 GB RAM, Android smartphone with USB debugging enabled (for APK testing) |
| **Software** | Windows 11 (with WSL2 Ubuntu for Buildozer) / Linux, Python 3.10+, VS Code, Android Debug Bridge (`adb`) |
| **Language / Tools** | Python 3, Kivy 2.3.0, KivyMD 1.2.0, SQLite3, Buildozer, `collections.deque`, `heapq`, `dataclasses`, `unittest` |

---

## 5. Methodology / Modules

- **Module 1: Core Python Data Structures (`ds/`)**
  Implements a `heapq` Min-Heap Priority Queue (Medical > On-Duty > Casual), `collections.deque` FIFO Queue, LIFO `Stack` & two-stack `UndoRedoStacks`, Singly Linked List `ApprovalChain` (`Advisor -> HOD`), and `StudentBST` Binary Search Tree.

- **Module 2: Hand-Written Algorithms (`algos/`)**
  Implements Bubble Sort, Merge Sort, and 3-way Quick Sort (benchmarked against Python's built-in Timsort), Linear Search for status filtering, Binary Search by ID/date, and Set/Interval-based overlapping leave date detection.

- **Module 3: Data Models, SQLite Storage & Workflow (`models/`, `db/`, `services/`)**
  Uses `dataclass` models (`User`, `LeaveRequest`, `DecisionAction`), `sqlite3` persistence across restarts, `dict` O(1) lookups, `set` uniqueness checks, `Counter` dashboard statistics, and validation rules.

- **Module 4: KivyMD Mobile UI & Live DS Demo (`ui/`, `main.py`, `buildozer.spec`)**
  Provides a Material Design mobile interface with Splash, Login, Student Portal, Apply Leave (`MDDatePicker`), Advisor/HOD Queue with Undo/Redo, and a live **DS Demo** screen for viva inspection, packaged as an Android APK via Buildozer.

---

## 6. Block Diagram / Flowchart

```mermaid
flowchart TD
    A["Student Logs In (dict O(1) lookup)"] --> B["Apply Leave (Type, From/To Dates, Reason)"]
    B --> C{"Validation: Dates, Balance <= 12, Set Overlap Check"}
    C -- "Invalid / Overlap" --> D["Show Error Snackbar"]
    C -- "Valid" --> E["Build ApprovalChain Linked List"]
    E --> F["Save to SQLite + Push to Advisor Priority Heap (Medical First) & FIFO Queue"]
    F --> G["Advisor Reviews (Pop from Heap / Queue)"]
    G -- "Reject" --> H["Status = Rejected (Record on Undo Stack)"]
    G -- "Approve & Days <= 3" --> I["Status = Approved + Deduct Balance (Record on Undo Stack)"]
    G -- "Approve & Days > 3" --> J["Advance Linked List -> HOD Priority Heap"]
    J --> K["HOD Reviews & Dashboard Counter Stats"]
    K -- "Approve" --> I
    K -- "Reject" --> H
```
