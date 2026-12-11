"""
db/database.py
==============
SQLite storage layer for Users and LeaveRequests.
Ensures all data survives app restarts on both desktop and Android.
"""

from __future__ import annotations

from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Iterator, Optional

from models.entities import LeaveRequest, User


class LeaveDatabase:
    """Lightweight SQLite wrapper using Python's built-in `sqlite3`."""

    def __init__(self, db_path: str | Path = "leave_app.db") -> None:
        self.db_path = str(db_path)
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Create tables if they do not already exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    department TEXT NOT NULL,
                    advisor_id TEXT,
                    casual_balance INTEGER NOT NULL DEFAULT 12
                )
                """
            )
            user_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            if "email" not in user_cols:
                conn.execute(
                    "ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''"
                )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leave_requests (
                    request_id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL,
                    student_name TEXT NOT NULL,
                    advisor_id TEXT NOT NULL,
                    class_incharge_name TEXT NOT NULL DEFAULT '',
                    hod_approval TEXT NOT NULL DEFAULT 'Not Required',
                    leave_type TEXT NOT NULL,
                    from_date TEXT NOT NULL,
                    to_date TEXT NOT NULL,
                    num_days INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_stage TEXT NOT NULL,
                    advisor_remarks TEXT NOT NULL DEFAULT '',
                    hod_remarks TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            # Migrate existing DBs safely if columns were added later
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(leave_requests)").fetchall()
            }
            if "class_incharge_name" not in cols:
                conn.execute(
                    "ALTER TABLE leave_requests ADD COLUMN class_incharge_name TEXT NOT NULL DEFAULT ''"
                )
            if "hod_approval" not in cols:
                conn.execute(
                    "ALTER TABLE leave_requests ADD COLUMN hod_approval TEXT NOT NULL DEFAULT 'Not Required'"
                )
            conn.commit()

    def count_users(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
            return int(row["cnt"]) if row else 0

    def upsert_user(self, user: User) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (
                    user_id, name, role, password_hash, email, department, advisor_id, casual_balance
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    name = excluded.name,
                    role = excluded.role,
                    password_hash = excluded.password_hash,
                    email = excluded.email,
                    department = excluded.department,
                    advisor_id = excluded.advisor_id,
                    casual_balance = excluded.casual_balance
                """,
                (
                    user.user_id,
                    user.name,
                    user.role,
                    user.password_hash,
                    user.email,
                    user.department,
                    user.advisor_id,
                    user.casual_balance,
                ),
            )
            conn.commit()

    def update_user_balance(self, user_id: str, new_balance: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET casual_balance = ? WHERE user_id = ?",
                (new_balance, user_id),
            )
            conn.commit()

    def get_all_users(self) -> list[User]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY user_id").fetchall()
            return [
                User(
                    user_id=row["user_id"],
                    name=row["name"],
                    role=row["role"],
                    password_hash=row["password_hash"],
                    email=row["email"],
                    department=row["department"],
                    advisor_id=row["advisor_id"],
                    casual_balance=int(row["casual_balance"]),
                )
                for row in rows
            ]

    def insert_leave_request(self, req: LeaveRequest) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO leave_requests (
                    request_id, student_id, student_name, advisor_id,
                    class_incharge_name, hod_approval,
                    leave_type, from_date, to_date, num_days, reason,
                    status, current_stage, advisor_remarks, hod_remarks, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.request_id,
                    req.student_id,
                    req.student_name,
                    req.advisor_id,
                    req.class_incharge_name,
                    req.hod_approval,
                    req.leave_type,
                    req.from_date,
                    req.to_date,
                    req.num_days,
                    req.reason,
                    req.status,
                    req.current_stage,
                    req.advisor_remarks,
                    req.hod_remarks,
                    req.created_at,
                ),
            )
            conn.commit()

    def update_leave_request(self, req: LeaveRequest) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE leave_requests SET
                    class_incharge_name = ?,
                    hod_approval = ?,
                    status = ?,
                    current_stage = ?,
                    advisor_remarks = ?,
                    hod_remarks = ?
                WHERE request_id = ?
                """,
                (
                    req.class_incharge_name,
                    req.hod_approval,
                    req.status,
                    req.current_stage,
                    req.advisor_remarks,
                    req.hod_remarks,
                    req.request_id,
                ),
            )
            conn.commit()

    def get_all_leave_requests(self) -> list[LeaveRequest]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM leave_requests ORDER BY created_at ASC, request_id ASC"
            ).fetchall()
            return [
                LeaveRequest(
                    request_id=row["request_id"],
                    student_id=row["student_id"],
                    student_name=row["student_name"],
                    advisor_id=row["advisor_id"],
                    class_incharge_name=row["class_incharge_name"],
                    hod_approval=row["hod_approval"],
                    leave_type=row["leave_type"],
                    from_date=row["from_date"],
                    to_date=row["to_date"],
                    num_days=int(row["num_days"]),
                    reason=row["reason"],
                    status=row["status"],
                    current_stage=row["current_stage"],
                    advisor_remarks=row["advisor_remarks"],
                    hod_remarks=row["hod_remarks"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    def get_leave_request(self, request_id: str) -> Optional[LeaveRequest]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM leave_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if row is None:
                return None
            return LeaveRequest(
                request_id=row["request_id"],
                student_id=row["student_id"],
                student_name=row["student_name"],
                advisor_id=row["advisor_id"],
                class_incharge_name=row["class_incharge_name"],
                hod_approval=row["hod_approval"],
                leave_type=row["leave_type"],
                from_date=row["from_date"],
                to_date=row["to_date"],
                num_days=int(row["num_days"]),
                reason=row["reason"],
                status=row["status"],
                current_stage=row["current_stage"],
                advisor_remarks=row["advisor_remarks"],
                hod_remarks=row["hod_remarks"],
                created_at=row["created_at"],
            )
