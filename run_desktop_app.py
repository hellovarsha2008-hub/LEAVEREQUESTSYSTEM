"""
run_desktop_app.py
==================
Portrait Phone-Sized Desktop GUI Runner (Tkinter + Pillow) for Windows/Python 3.14.
Uses the exact same SQLite DB, Data Structures (`ds/`), Algorithms (`algos/`),
and `LeaveService` as the KivyMD Android app (`main.py`).
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Optional

from PIL import Image, ImageTk

from db.database import LeaveDatabase
from models.entities import LeaveRequest, User
from seed import seed_database
from services.leave_service import LeaveService, ValidationError

# Theme colors matching assets/logo.png
BLUE_PRIMARY = "#1565C0"
BLUE_LIGHT = "#E3F2FD"
ORANGE_ACCENT = "#F46D3F"
BG_COLOR = "#F4F6FA"
CARD_BG = "#FFFFFF"

STATUS_STYLES = {
    "Pending": ("#FFF3E0", "#E65100"),
    "Approved": ("#E8F5E9", "#1B5E20"),
    "Rejected": ("#FFEBEE", "#B71C1C"),
    "Cancelled": ("#ECEFF1", "#455A64"),
}


class DesktopLeaveApp(tk.Tk):
    """Phone-sized portrait desktop GUI for the College Leave Portal."""

    def __init__(self) -> None:
        super().__init__()
        self.title("College Leave Portal (Phone Preview)")
        self.geometry("420x780")
        self.configure(bg=BG_COLOR)
        self.resizable(False, True)

        self.db = LeaveDatabase(Path(__file__).parent / "leave_app.db")
        seed_database(self.db)
        self.service = LeaveService(self.db)
        self.current_user: Optional[User] = None
        self.prev_view = "login"
        self._logo_img: Optional[ImageTk.PhotoImage] = None
        self._load_logo()

        self.container = tk.Frame(self, bg=BG_COLOR)
        self.container.pack(fill="both", expand=True)
        self.show_login()

    def _load_logo(self) -> None:
        logo_path = Path(__file__).parent / "assets" / "logo.png"
        if logo_path.exists():
            img = Image.open(logo_path).resize((96, 96), Image.Resampling.LANCZOS)
            self._logo_img = ImageTk.PhotoImage(img)

    def _clear_container(self) -> None:
        for w in self.container.winfo_children():
            w.destroy()

    def _make_header(self, title: str, right_buttons: list[tuple[str, callable]] | None = None) -> tk.Frame:
        bar = tk.Frame(self.container, bg=BLUE_PRIMARY, height=54)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(
            bar, text=title, bg=BLUE_PRIMARY, fg="white",
            font=("Segoe UI", 12, "bold"), padx=12
        ).pack(side="left", pady=10)
        if right_buttons:
            for txt, cmd in reversed(right_buttons):
                tk.Button(
                    bar, text=txt, command=cmd, bg=ORANGE_ACCENT, fg="white",
                    relief="flat", font=("Segoe UI", 9, "bold"), padx=8, pady=4
                ).pack(side="right", padx=4, pady=10)
        return bar

    # ------------------------------------------------------------------
    # Login & Registration Screens
    # ------------------------------------------------------------------
    def show_login(self, prefill_email: str = "") -> None:
        self._clear_container()
        self.prev_view = "login"

        top = tk.Frame(self.container, bg=BLUE_PRIMARY, pady=18)
        top.pack(fill="x")
        if self._logo_img is not None:
            tk.Label(top, image=self._logo_img, bg=BLUE_PRIMARY).pack()
        tk.Label(
            top, text="College Leave Portal", bg=BLUE_PRIMARY, fg="white",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=(6, 0))
        tk.Label(
            top, text="Python Data Structures & Algorithms Project",
            bg=BLUE_PRIMARY, fg="#BBDEFB", font=("Segoe UI", 9)
        ).pack()

        card = tk.Frame(self.container, bg=CARD_BG, bd=1, relief="solid", padx=18, pady=16)
        card.pack(fill="x", padx=20, pady=14)

        tk.Label(card, text="Email ID (or User ID)", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        uid_var = tk.StringVar(value=prefill_email)
        tk.Entry(card, textvariable=uid_var, font=("Segoe UI", 11)).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Password (demo: pass123)", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        pw_var = tk.StringVar()
        tk.Entry(card, textvariable=pw_var, show="*", font=("Segoe UI", 11)).pack(fill="x", pady=(2, 14))

        def attempt_login() -> None:
            try:
                user = self.service.authenticate(uid_var.get(), pw_var.get())
            except ValidationError as exc:
                messagebox.showerror("Login Failed", str(exc))
                return
            self.current_user = user
            if user.role == "Student":
                self.show_student_home()
            else:
                self.show_approver_home()

        tk.Button(
            card, text="LOGIN", command=attempt_login, bg=BLUE_PRIMARY, fg="white",
            font=("Segoe UI", 11, "bold"), relief="flat", pady=8
        ).pack(fill="x")

        tk.Button(
            card, text="New User? Register with Email ID", command=self.show_register,
            bg=ORANGE_ACCENT, fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=7
        ).pack(fill="x", pady=(8, 0))

        tk.Label(
            self.container, text="Quick Demo Accounts (tap to fill):",
            bg=BG_COLOR, font=("Segoe UI", 9)
        ).pack()
        demo_row = tk.Frame(self.container, bg=BG_COLOR)
        demo_row.pack(fill="x", padx=20, pady=6)
        for label, email_id, color in [
            ("Student", "aarav@college.edu", BLUE_PRIMARY),
            ("Incharge", "priya.adv@college.edu", BLUE_PRIMARY),
            ("HOD", "hod@college.edu", ORANGE_ACCENT),
        ]:
            tk.Button(
                demo_row, text=label, bg=color, fg="white", relief="flat",
                font=("Segoe UI", 9, "bold"), pady=6,
                command=lambda em=email_id: (uid_var.set(em), pw_var.set("pass123"))
            ).pack(side="left", expand=True, fill="x", padx=4)

        tk.Button(
            self.container, text="Open Live DS & Algo Inspector",
            command=self.show_ds_demo, bg="#37474F", fg="white",
            relief="flat", font=("Segoe UI", 10, "bold"), pady=8
        ).pack(fill="x", padx=20, pady=10)

    def show_register(self) -> None:
        self._clear_container()
        self._make_header("Register with Email", [("Back to Login", self.show_login)])

        card = tk.Frame(self.container, bg=CARD_BG, bd=1, relief="solid", padx=18, pady=16)
        card.pack(fill="x", padx=20, pady=16)

        tk.Label(card, text="Full Name", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        name_var = tk.StringVar()
        tk.Entry(card, textvariable=name_var, font=("Segoe UI", 11)).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Email ID", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        email_var = tk.StringVar()
        tk.Entry(card, textvariable=email_var, font=("Segoe UI", 11)).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Password (min 4 chars)", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        pw_var = tk.StringVar()
        tk.Entry(card, textvariable=pw_var, show="*", font=("Segoe UI", 11)).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Role", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        role_var = tk.StringVar(value="Student")
        ttk.Combobox(card, textvariable=role_var, values=["Student", "Advisor", "HOD"], state="readonly").pack(fill="x", pady=(2, 14))

        def do_register() -> None:
            try:
                user = self.service.register_user(
                    name=name_var.get(),
                    email=email_var.get(),
                    password=pw_var.get(),
                    role=role_var.get(),
                )
            except ValidationError as exc:
                messagebox.showerror("Registration Failed", str(exc))
                return
            messagebox.showinfo(
                "Registered",
                f"Account created for {user.name} ({user.email}).\nNow log in with your Email ID & Password!",
            )
            self.show_login(prefill_email=user.email)

        tk.Button(
            card, text="REGISTER", command=do_register, bg=ORANGE_ACCENT, fg="white",
            font=("Segoe UI", 11, "bold"), relief="flat", pady=8
        ).pack(fill="x")

    # ------------------------------------------------------------------
    # Student Home & Apply Leave
    # ------------------------------------------------------------------
    def show_student_home(self, status_filter: str = "All", sort_by: str = "date") -> None:
        self._clear_container()
        self.prev_view = "student"
        user = self.current_user
        assert user is not None

        self._make_header(
            f"Student: {user.name}",
            [("DS Demo", self.show_ds_demo), ("Logout", self.logout)],
        )

        banner = tk.Frame(self.container, bg=BLUE_LIGHT, padx=12, pady=8)
        banner.pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(
            banner, text=f"{user.user_id} | Casual Balance: {user.casual_balance}/12 days",
            bg=BLUE_LIGHT, fg=BLUE_PRIMARY, font=("Segoe UI", 10, "bold")
        ).pack(side="left")
        tk.Button(
            banner, text="+ Apply Leave", command=self.show_apply_leave,
            bg=ORANGE_ACCENT, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), padx=8
        ).pack(side="right")

        # Filter & Sort Controls
        ctrl = tk.Frame(self.container, bg=BG_COLOR, padx=12, pady=4)
        ctrl.pack(fill="x")
        status_var = tk.StringVar(value=status_filter)
        sort_var = tk.StringVar(value=sort_by)

        tk.Label(ctrl, text="Status:", bg=BG_COLOR, font=("Segoe UI", 9)).pack(side="left")
        ttk.Combobox(ctrl, textvariable=status_var, values=["All", "Pending", "Approved", "Rejected", "Cancelled"], width=11, state="readonly").pack(side="left", padx=4)
        tk.Label(ctrl, text="Sort:", bg=BG_COLOR, font=("Segoe UI", 9)).pack(side="left")
        ttk.Combobox(ctrl, textvariable=sort_var, values=["date", "status", "student_name"], width=12, state="readonly").pack(side="left", padx=4)
        tk.Button(
            ctrl, text="Apply", bg=BLUE_PRIMARY, fg="white", relief="flat",
            command=lambda: self.show_student_home(status_var.get(), sort_var.get())
        ).pack(side="left", padx=4)

        history = self.service.get_student_history(user.user_id)
        filtered = self.service.filter_by_status(history, status_filter)
        reqs = self.service.sort_requests(filtered, sort_by=sort_by, reverse=True)

        self._render_scrollable_cards(reqs, mode="student", on_refresh=lambda: self.show_student_home(status_filter, sort_by))

    def show_apply_leave(self) -> None:
        self._clear_container()
        user = self.current_user
        assert user is not None
        self._make_header("Apply for Leave", [("Back", self.show_student_home)])

        card = tk.Frame(self.container, bg=CARD_BG, bd=1, relief="solid", padx=16, pady=16)
        card.pack(fill="x", padx=16, pady=16)

        tk.Label(card, text="Leave Type", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        lt_var = tk.StringVar(value="Casual")
        ttk.Combobox(card, textvariable=lt_var, values=["Casual", "Medical", "On-Duty"], state="readonly").pack(fill="x", pady=(2, 10))

        default_from = (date.today() + timedelta(days=7)).isoformat()
        default_to = (date.today() + timedelta(days=8)).isoformat()

        tk.Label(card, text="From Date (YYYY-MM-DD)", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        from_var = tk.StringVar(value=default_from)
        tk.Entry(card, textvariable=from_var).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="To Date (YYYY-MM-DD)", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        to_var = tk.StringVar(value=default_to)
        tk.Entry(card, textvariable=to_var).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Class Incharge Name", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        incharge_var = tk.StringVar()
        tk.Entry(card, textvariable=incharge_var).pack(fill="x", pady=(2, 10))

        tk.Label(card, text="Reason", bg=CARD_BG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        reason_var = tk.StringVar()
        tk.Entry(card, textvariable=reason_var).pack(fill="x", pady=(2, 14))

        def submit() -> None:
            try:
                req = self.service.apply_leave(
                    user.user_id,
                    lt_var.get(),
                    from_var.get(),
                    to_var.get(),
                    reason_var.get(),
                    class_incharge_name=incharge_var.get(),
                )
            except ValidationError as exc:
                messagebox.showerror("Validation Error", str(exc))
                return
            messagebox.showinfo(
                "Submitted",
                f"{req.request_id} sent to Class Incharge ({req.class_incharge_name}), then HOD Approval!",
            )
            self.show_student_home()

        tk.Button(
            card, text="SUBMIT LEAVE REQUEST", command=submit,
            bg=ORANGE_ACCENT, fg="white", font=("Segoe UI", 11, "bold"), relief="flat", pady=8
        ).pack(fill="x")

    # ------------------------------------------------------------------
    # Approver (Advisor & HOD) Home
    # ------------------------------------------------------------------
    def show_approver_home(self, use_priority: bool = True, sort_by: str = "queue") -> None:
        self._clear_container()
        self.prev_view = "approver"
        user = self.current_user
        assert user is not None

        def do_undo() -> None:
            try:
                act = self.service.undo_last_decision()
                messagebox.showinfo("Undo", f"Undid {act.decision} on {act.request_id}")
                self.show_approver_home(use_priority, sort_by)
            except ValidationError as exc:
                messagebox.showwarning("Undo", str(exc))

        def do_redo() -> None:
            try:
                act = self.service.redo_last_decision()
                messagebox.showinfo("Redo", f"Redid {act.decision} on {act.request_id}")
                self.show_approver_home(use_priority, sort_by)
            except ValidationError as exc:
                messagebox.showwarning("Redo", str(exc))

        self._make_header(
            f"{user.role}: {user.name}",
            [("Undo", do_undo), ("Redo", do_redo), ("DS", self.show_ds_demo), ("Logout", self.logout)],
        )

        if user.role == "HOD":
            stats = self.service.get_dashboard_stats()
            by_s = stats["by_status"]
            s_box = tk.Frame(self.container, bg=BLUE_LIGHT, padx=10, pady=8)
            s_box.pack(fill="x", padx=12, pady=(8, 4))
            tk.Label(
                s_box,
                text=(
                    f"HOD Dashboard (Counter + Sweep-Line):\n"
                    f"Total: {stats['total_requests']} | Pending: {by_s.get('Pending', 0)} | "
                    f"Approved: {by_s.get('Approved', 0)} | Approved Days: {stats['total_approved_days']}\n"
                    f"Peak Concurrent Leave: {stats['peak_concurrent']} on {stats['peak_date']}"
                ),
                bg=BLUE_LIGHT, fg=BLUE_PRIMARY, justify="left", font=("Segoe UI", 8, "bold")
            ).pack(anchor="w")

        ctrl = tk.Frame(self.container, bg=BG_COLOR, padx=12, pady=6)
        ctrl.pack(fill="x")
        prio_var = tk.BooleanVar(value=use_priority)
        tk.Checkbutton(
            ctrl, text="Medical Priority Heap", variable=prio_var, bg=BG_COLOR,
            command=lambda: self.show_approver_home(prio_var.get(), sort_var.get())
        ).pack(side="left")

        sort_var = tk.StringVar(value=sort_by)
        ttk.Combobox(ctrl, textvariable=sort_var, values=["queue", "date", "status", "student_name"], width=12, state="readonly").pack(side="left", padx=4)
        tk.Button(
            ctrl, text="Sort", bg=BLUE_PRIMARY, fg="white", relief="flat",
            command=lambda: self.show_approver_home(prio_var.get(), sort_var.get())
        ).pack(side="left")

        reqs = self.service.get_pending_queue(user, use_priority=use_priority)
        if sort_by != "queue":
            reqs = self.service.sort_requests(reqs, sort_by=sort_by)

        self._render_scrollable_cards(reqs, mode="approver", on_refresh=lambda: self.show_approver_home(use_priority, sort_by))

    # ------------------------------------------------------------------
    # Shared Scrollable Cards
    # ------------------------------------------------------------------
    def _render_scrollable_cards(self, reqs: list[LeaveRequest], mode: str, on_refresh: callable) -> None:
        canvas = tk.Canvas(self.container, bg=BG_COLOR, highlightthickness=0)
        scroll = ttk.Scrollbar(self.container, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=BG_COLOR)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=400)
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scroll.pack(side="right", fill="y")

        if not reqs:
            tk.Label(inner, text="No requests to display.", bg=BG_COLOR, fg="#607D8B", pady=40).pack()
            return

        for req in reqs:
            card = tk.Frame(inner, bg=CARD_BG, bd=1, relief="solid", padx=12, pady=10)
            card.pack(fill="x", padx=8, pady=6)

            top = tk.Frame(card, bg=CARD_BG)
            top.pack(fill="x")
            tk.Label(
                top, text=f"{req.request_id} • {req.leave_type}",
                bg=CARD_BG, fg=ORANGE_ACCENT if req.leave_type == "Medical" else BLUE_PRIMARY,
                font=("Segoe UI", 10, "bold")
            ).pack(side="left")

            s_bg, s_fg = STATUS_STYLES.get(req.status, ("#ECEFF1", "#455A64"))
            tk.Label(
                top, text=req.status.upper(), bg=s_bg, fg=s_fg,
                font=("Segoe UI", 8, "bold"), padx=6, pady=2
            ).pack(side="right")

            tk.Label(
                card, text=f"{req.student_name} ({req.student_id}) | {req.from_date} to {req.to_date} ({req.num_days}d)",
                bg=CARD_BG, font=("Segoe UI", 9, "bold")
            ).pack(anchor="w", pady=(4, 0))
            tk.Label(card, text=f"Reason: {req.reason}", bg=CARD_BG, fg="#546E7A", font=("Segoe UI", 8)).pack(anchor="w")

            info_grid = tk.Frame(card, bg="#F8FAFC", padx=6, pady=4)
            info_grid.pack(fill="x", pady=(4, 2))
            tk.Label(
                info_grid,
                text=f"Class Incharge: {req.class_incharge_name or req.advisor_id}",
                bg="#F8FAFC", fg="#263238", font=("Segoe UI", 8, "bold")
            ).pack(anchor="w")
            hod_color = "#1B5E20" if req.hod_approval == "Approved" else ("#B71C1C" if "Rejected" in req.hod_approval else "#E65100" if req.hod_approval == "Pending" else "#546E7A")
            tk.Label(
                info_grid,
                text=f"HOD Approval: {req.hod_approval}",
                bg="#F8FAFC", fg=hod_color, font=("Segoe UI", 8, "bold")
            ).pack(anchor="w")

            chain_str = " -> ".join(
                f"{n['role']}({n['status']})" for n in (req.approval_chain.to_list() if req.approval_chain else [])
            )
            tk.Label(card, text=f"Flow: {chain_str}", bg=CARD_BG, fg=BLUE_PRIMARY, font=("Segoe UI", 8)).pack(anchor="w")

            if mode == "approver":
                warn = self.service.get_shortage_warning(req)
                if warn:
                    tk.Label(card, text=f"! {warn}", bg=CARD_BG, fg="#D84315", font=("Segoe UI", 8, "bold")).pack(anchor="w")

            btns = tk.Frame(card, bg=CARD_BG)
            btns.pack(fill="x", pady=(6, 0))
            if mode == "student" and req.status == "Pending":
                tk.Button(
                    btns, text="Cancel Request", bg="#FFEBEE", fg="#C62828", relief="flat",
                    command=lambda r=req: (self.service.cancel_leave(self.current_user.user_id, r.request_id), on_refresh())
                ).pack(side="left")
            elif mode == "approver" and req.status == "Pending":
                def decide(r: LeaveRequest, dec: str) -> None:
                    rem = simpledialog.askstring("Remarks", f"Remarks for {dec} {r.request_id}:", parent=self) or ""
                    try:
                        updated = self.service.process_decision(self.current_user, r.request_id, dec, rem)
                        messagebox.showinfo("Updated", f"{updated.request_id} -> {updated.status} (Stage: {updated.current_stage})")
                        on_refresh()
                    except ValidationError as exc:
                        messagebox.showerror("Error", str(exc))

                tk.Button(btns, text="APPROVE", bg="#2E7D32", fg="white", relief="flat", padx=10, command=lambda r=req: decide(r, "Approved")).pack(side="left", padx=(0, 6))
                tk.Button(btns, text="REJECT", bg="#C62828", fg="white", relief="flat", padx=10, command=lambda r=req: decide(r, "Rejected")).pack(side="left")

    # ------------------------------------------------------------------
    # Live DS & Algo Inspector
    # ------------------------------------------------------------------
    def show_ds_demo(self) -> None:
        self._clear_container()
        back_fn = {
            "login": self.show_login,
            "student": self.show_student_home,
            "approver": self.show_approver_home,
        }.get(self.prev_view, self.show_login)
        self._make_header("DS & Algo Live Inspector", [("Back", back_fn)])

        txt = tk.Text(self.container, wrap="word", font=("Consolas", 9), bg=CARD_BG, padx=10, pady=10)
        txt.pack(fill="both", expand=True, padx=10, pady=10)

        lines = ["=== 1. PRIORITY HEAP (heapq) ==="]
        for adv_id, pq in self.service.advisor_priority_queues.items():
            for rank, seq, req in pq.to_debug_entries():
                lines.append(f"[{adv_id}] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})")
        for rank, seq, req in self.service.hod_priority_queue.to_debug_entries():
            lines.append(f"[HOD] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})")

        lines.append("\n=== 2. FIFO QUEUE (deque) ===")
        for adv_id, fq in self.service.advisor_fifo_queues.items():
            for req in fq.to_list():
                lines.append(f"[{adv_id}] {req.request_id} ({req.leave_type})")

        snap = self.service.undo_redo.snapshot()
        lines.append("\n=== 3. UNDO / REDO STACKS (list) ===")
        lines.append(f"Undo: {[f'{a.request_id}:{a.decision}' for a in snap['undo']]}")
        lines.append(f"Redo: {[f'{a.request_id}:{a.decision}' for a in snap['redo']]}")

        lines.append("\n=== 4. STUDENT BST IN-ORDER ===")
        lines.append(", ".join(u.user_id for u in self.service.student_bst.inorder()))

        lines.append("\n=== 5. LINKED LIST (ApprovalChain) ===")
        all_reqs = list(self.service.requests_by_id.values())
        for r in all_reqs[:5]:
            lines.append(f"{r.request_id} ({r.num_days}d): {r.approval_chain}")

        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")

    def logout(self) -> None:
        self.current_user = None
        self.show_login()


if __name__ == "__main__":
    DesktopLeaveApp().mainloop()
