"""
ui/screens.py
=============
All KivyMD Screens for the Leave Request Processing & Approval System:
- SplashScreen       : Displays college logo & transitions to Login
- LoginScreen        : Logo header, credentials, quick-demo buttons, DS Demo access
- StudentHomeScreen  : Balance banner, status filter, Sort-by menu, history cards, FAB
- ApplyLeaveScreen   : Leave type, MDDatePicker integration, validation snackbars
- ApproverHomeScreen : Advisor/HOD pending queue (Heap vs FIFO toggle), Undo/Redo, HOD stats
- DsDemoScreen       : Live visual inspector of Heap, Queue, Stacks, Linked List & Sort timings
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.card import MDCard
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.pickers import MDDatePicker
from kivymd.uix.screen import MDScreen
from kivymd.uix.snackbar import MDSnackbar
from kivymd.uix.textfield import MDTextField

from models.entities import LeaveRequest
from services.leave_service import LeaveService, ValidationError
from ui.widgets import LeaveRequestCard


def show_snackbar(message: str, is_error: bool = False) -> None:
    """Display a Material snackbar at the bottom of the screen."""
    bg = [0.78, 0.16, 0.16, 1] if is_error else [0.10, 0.42, 0.72, 1]
    sb = MDSnackbar(
        MDLabel(
            text=message,
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
        ),
        md_bg_color=bg,
        duration=2.5,
    )
    sb.open()


def get_logo_path() -> str:
    """Return assets/logo.png path if present, else empty string."""
    logo = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    return str(logo) if logo.exists() else ""


class SplashScreen(MDScreen):
    """Splash screen showing the college logo before moving to Login."""

    def on_enter(self, *args) -> None:
        logo_path = get_logo_path()
        if "splash_logo" in self.ids:
            if logo_path:
                self.ids.splash_logo.source = logo_path
            else:
                self.ids.splash_logo.opacity = 0
                if "splash_placeholder" in self.ids:
                    self.ids.splash_placeholder.text = "Put logo at assets/logo.png"
        Clock.schedule_once(self._go_login, 1.5)

    def _go_login(self, _dt: float) -> None:
        if self.manager and self.manager.current == "splash":
            self.manager.current = "login"


class LoginScreen(MDScreen):
    """Login screen with college logo header and quick-demo account helpers."""

    def on_enter(self, *args) -> None:
        logo_path = get_logo_path()
        if "login_logo" in self.ids and logo_path:
            self.ids.login_logo.source = logo_path

    def fill_demo(self, user_id: str, password: str = "pass123") -> None:
        self.ids.user_id_field.text = user_id
        self.ids.password_field.text = password

    def do_login(self) -> None:
        app = MDApp.get_running_app()
        service: LeaveService = app.service
        uid = self.ids.user_id_field.text
        pw = self.ids.password_field.text
        try:
            user = service.authenticate(uid, pw)
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)
            return

        app.current_user = user
        self.ids.password_field.text = ""
        show_snackbar(f"Welcome, {user.name} ({user.role})")
        if user.role == "Student":
            self.manager.current = "student_home"
        else:
            self.manager.current = "approver_home"

    def open_register(self) -> None:
        self.manager.current = "register"

    def open_ds_demo(self) -> None:
        app = MDApp.get_running_app()
        app.previous_screen = "login"
        self.manager.current = "ds_demo"


class RegisterScreen(MDScreen):
    """Registration screen using Email ID and Password."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.selected_role = "Student"
        self.role_menu: Optional[MDDropdownMenu] = None

    def open_role_menu(self, caller) -> None:
        items = [
            {"text": "Student", "on_release": lambda: self._set_role("Student")},
            {"text": "Advisor", "on_release": lambda: self._set_role("Advisor")},
            {"text": "HOD", "on_release": lambda: self._set_role("HOD")},
        ]
        self.role_menu = MDDropdownMenu(caller=caller, items=items, width_mult=3)
        self.role_menu.open()

    def _set_role(self, role: str) -> None:
        self.selected_role = role
        self.ids.reg_role_btn.text = f"Role: {role}"
        if self.role_menu:
            self.role_menu.dismiss()

    def do_register(self) -> None:
        app = MDApp.get_running_app()
        try:
            user = app.service.register_user(
                name=self.ids.reg_name_field.text,
                email=self.ids.reg_email_field.text,
                password=self.ids.reg_password_field.text,
                role=self.selected_role,
            )
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)
            return
        show_snackbar(f"Registered {user.email}! Please log in.")
        login_screen = self.manager.get_screen("login")
        login_screen.ids.user_id_field.text = user.email
        self.manager.current = "login"

    def go_login(self) -> None:
        self.manager.current = "login"


class StudentHomeScreen(MDScreen):
    """Student dashboard: casual balance, status filter, hand-written sort menu, history."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.status_filter = "All"
        self.sort_by = "date"
        self.sort_menu: Optional[MDDropdownMenu] = None
        self.detail_dialog: Optional[MDDialog] = None

    def on_enter(self, *args) -> None:
        self.refresh_list()

    def set_status_filter(self, status: str) -> None:
        self.status_filter = status
        self.refresh_list()

    def open_sort_menu(self, caller) -> None:
        items = [
            {"text": "Sort by Date", "on_release": lambda: self._set_sort("date")},
            {"text": "Sort by Status", "on_release": lambda: self._set_sort("status")},
            {"text": "Sort by Name", "on_release": lambda: self._set_sort("student_name")},
        ]
        self.sort_menu = MDDropdownMenu(caller=caller, items=items, width_mult=3)
        self.sort_menu.open()

    def _set_sort(self, field: str) -> None:
        self.sort_by = field
        if self.sort_menu:
            self.sort_menu.dismiss()
        self.refresh_list()

    def refresh_list(self) -> None:
        app = MDApp.get_running_app()
        user = app.current_user
        if user is None:
            return
        service: LeaveService = app.service

        self.ids.student_header.text = (
            f"{user.name} ({user.user_id})  •  Casual Balance: {user.casual_balance}/12"
        )
        self.ids.sort_info_lbl.text = (
            f"Filter: {self.status_filter} | Sort by: {self.sort_by}"
        )

        history = service.get_student_history(user.user_id)
        filtered = service.filter_by_status(history, self.status_filter)
        sorted_reqs = service.sort_requests(
            filtered, sort_by=self.sort_by, reverse=True
        )

        container = self.ids.student_cards_box
        container.clear_widgets()

        if not sorted_reqs:
            container.add_widget(
                MDLabel(
                    text="No leave requests found.\nTap + to apply for a new leave.",
                    halign="center",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(120),
                )
            )
            return

        for req in sorted_reqs:
            container.add_widget(
                LeaveRequestCard(
                    req=req,
                    mode="student",
                    on_tap=self.show_details,
                    on_cancel=self.cancel_request,
                )
            )

    def show_details(self, req: LeaveRequest) -> None:
        app = MDApp.get_running_app()
        app.service.record_viewed(req.request_id)
        chain_lines = "\n".join(
            f"• {n['role']}: {n['status']} ({n['remarks'] or 'No remarks'})"
            for n in (req.approval_chain.to_list() if req.approval_chain else [])
        )
        body = (
            f"Type: {req.leave_type} ({req.num_days} days)\n"
            f"Dates: {req.from_date} to {req.to_date}\n"
            f"Class Incharge: {req.class_incharge_name or req.advisor_id}\n"
            f"HOD Approval: {req.hod_approval}\n"
            f"Status: {req.status}\n"
            f"Reason: {req.reason}\n\n"
            f"Approval Chain:\n{chain_lines}"
        )
        self.detail_dialog = MDDialog(
            title=f"Request {req.request_id}",
            text=body,
            buttons=[
                MDFlatButton(
                    text="BACK (POP STACK)",
                    on_release=lambda *_: self._close_detail_pop(app.service),
                )
            ],
        )
        self.detail_dialog.open()

    def _close_detail_pop(self, service: LeaveService) -> None:
        popped = service.pop_recently_viewed()
        if self.detail_dialog:
            self.detail_dialog.dismiss()
        if popped:
            show_snackbar(f"Popped {popped} from Recently Viewed stack")

    def cancel_request(self, req: LeaveRequest) -> None:
        app = MDApp.get_running_app()
        try:
            app.service.cancel_leave(app.current_user.user_id, req.request_id)
            show_snackbar(f"Cancelled {req.request_id}")
            self.refresh_list()
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)

    def open_apply_leave(self) -> None:
        self.manager.current = "apply_leave"

    def open_ds_demo(self) -> None:
        app = MDApp.get_running_app()
        app.previous_screen = "student_home"
        self.manager.current = "ds_demo"

    def logout(self) -> None:
        MDApp.get_running_app().current_user = None
        self.manager.current = "login"


class ApplyLeaveScreen(MDScreen):
    """Form for students to apply for Casual, Medical, or On-Duty leave."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.selected_type = "Casual"
        self.type_menu: Optional[MDDropdownMenu] = None

    def on_enter(self, *args) -> None:
        self.selected_type = "Casual"
        self.ids.leave_type_btn.text = "Leave Type: Casual"
        self.ids.class_incharge_field.text = ""
        self.ids.from_date_field.text = ""
        self.ids.to_date_field.text = ""
        self.ids.reason_field.text = ""

    def open_type_menu(self, caller) -> None:
        items = [
            {"text": "Casual", "on_release": lambda: self._set_type("Casual")},
            {"text": "Medical (High Priority)", "on_release": lambda: self._set_type("Medical")},
            {"text": "On-Duty", "on_release": lambda: self._set_type("On-Duty")},
        ]
        self.type_menu = MDDropdownMenu(caller=caller, items=items, width_mult=4)
        self.type_menu.open()

    def _set_type(self, leave_type: str) -> None:
        self.selected_type = leave_type
        self.ids.leave_type_btn.text = f"Leave Type: {leave_type}"
        if self.type_menu:
            self.type_menu.dismiss()

    def pick_date(self, target_field_id: str) -> None:
        picker = MDDatePicker()
        picker.bind(
            on_save=lambda instance, value, date_range: self._on_date_picked(
                target_field_id, value
            )
        )
        picker.open()

    def _on_date_picked(self, field_id: str, value) -> None:
        self.ids[field_id].text = value.strftime("%Y-%m-%d")

    def submit_leave(self) -> None:
        app = MDApp.get_running_app()
        user = app.current_user
        if user is None:
            return
        try:
            req = app.service.apply_leave(
                student_id=user.user_id,
                leave_type=self.selected_type,
                from_date_str=self.ids.from_date_field.text,
                to_date_str=self.ids.to_date_field.text,
                reason=self.ids.reason_field.text,
                class_incharge_name=self.ids.class_incharge_field.text,
            )
            show_snackbar(
                f"Submitted {req.request_id} -> Class Incharge ({req.class_incharge_name}) -> HOD Approval"
            )
            self.manager.current = "student_home"
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)

    def go_back(self) -> None:
        self.manager.current = "student_home"


class ApproverHomeScreen(MDScreen):
    """Shared screen for Class Advisor and HOD with Heap/FIFO toggle, Undo/Redo, and Stats."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.use_priority = True
        self.sort_by = "queue"
        self.remarks_dialog: Optional[MDDialog] = None
        self.remarks_field: Optional[MDTextField] = None
        self.sort_menu: Optional[MDDropdownMenu] = None

    def on_enter(self, *args) -> None:
        self.refresh_queue()

    def toggle_queue_mode(self, active: bool) -> None:
        self.use_priority = active
        self.refresh_queue()

    def open_sort_menu(self, caller) -> None:
        items = [
            {"text": "Queue Order (Default)", "on_release": lambda: self._set_sort("queue")},
            {"text": "Sort by Date", "on_release": lambda: self._set_sort("date")},
            {"text": "Sort by Status", "on_release": lambda: self._set_sort("status")},
            {"text": "Sort by Student Name", "on_release": lambda: self._set_sort("student_name")},
        ]
        self.sort_menu = MDDropdownMenu(caller=caller, items=items, width_mult=4)
        self.sort_menu.open()

    def _set_sort(self, field: str) -> None:
        self.sort_by = field
        if self.sort_menu:
            self.sort_menu.dismiss()
        self.refresh_queue()

    def refresh_queue(self) -> None:
        app = MDApp.get_running_app()
        user = app.current_user
        if user is None:
            return
        service: LeaveService = app.service

        self.ids.approver_header.text = f"{user.name}  •  {user.role}"
        mode_name = "Priority Heap (Medical First)" if self.use_priority else "FIFO Queue"
        self.ids.queue_mode_lbl.text = f"Mode: {mode_name} | Sort: {self.sort_by}"

        # Show HOD statistics card only for HOD
        stats_card = self.ids.hod_stats_card
        if user.role == "HOD":
            stats = service.get_dashboard_stats()
            by_s = stats["by_status"]
            by_t = stats["by_type"]
            stats_card.height = dp(105)
            stats_card.opacity = 1
            self.ids.hod_stats_lbl.text = (
                f"HOD Dashboard (Counter/dict + Sweep-Line):\n"
                f"Total: {stats['total_requests']} | Approved Days: {stats['total_approved_days']} | "
                f"Pending: {by_s.get('Pending', 0)} | Approved: {by_s.get('Approved', 0)}\n"
                f"Peak Concurrent Leave: {stats.get('peak_concurrent', 0)} on {stats.get('peak_date') or 'N/A'}\n"
                f"Types -> Casual: {by_t.get('Casual', 0)}, Medical: {by_t.get('Medical', 0)}, "
                f"On-Duty: {by_t.get('On-Duty', 0)}"
            )
        else:
            stats_card.height = 0
            stats_card.opacity = 0

        reqs = service.get_pending_queue(user, use_priority=self.use_priority)
        if self.sort_by != "queue":
            reqs = service.sort_requests(reqs, sort_by=self.sort_by)

        container = self.ids.approver_cards_box
        container.clear_widgets()
        if not reqs:
            container.add_widget(
                MDLabel(
                    text="Pending queue is empty! All caught up.",
                    halign="center",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(120),
                )
            )
            return

        for req in reqs:
            warning = service.get_shortage_warning(req)
            container.add_widget(
                LeaveRequestCard(
                    req=req,
                    mode="approver",
                    warning_text=warning,
                    on_approve=lambda r: self.prompt_decision(r, "Approved"),
                    on_reject=lambda r: self.prompt_decision(r, "Rejected"),
                )
            )

    def prompt_decision(self, req: LeaveRequest, decision: str) -> None:
        self.remarks_field = MDTextField(
            hint_text="Remarks (optional)",
            mode="rectangle",
        )
        self.remarks_dialog = MDDialog(
            title=f"{decision} {req.request_id}?",
            type="custom",
            content_cls=self.remarks_field,
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    on_release=lambda *_: self.remarks_dialog.dismiss(),
                ),
                MDRaisedButton(
                    text=decision.upper(),
                    on_release=lambda *_: self._confirm_decision(req, decision),
                ),
            ],
        )
        self.remarks_dialog.open()

    def _confirm_decision(self, req: LeaveRequest, decision: str) -> None:
        app = MDApp.get_running_app()
        remarks = self.remarks_field.text if self.remarks_field else ""
        if self.remarks_dialog:
            self.remarks_dialog.dismiss()
        try:
            updated = app.service.process_decision(
                app.current_user, req.request_id, decision, remarks
            )
            show_snackbar(
                f"{updated.request_id} -> {updated.status} (Stage: {updated.current_stage})"
            )
            self.refresh_queue()
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)

    def do_undo(self) -> None:
        app = MDApp.get_running_app()
        try:
            act = app.service.undo_last_decision()
            show_snackbar(f"Undid {act.decision} on {act.request_id}")
            self.refresh_queue()
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)

    def do_redo(self) -> None:
        app = MDApp.get_running_app()
        try:
            act = app.service.redo_last_decision()
            show_snackbar(f"Redid {act.decision} on {act.request_id}")
            self.refresh_queue()
        except ValidationError as exc:
            show_snackbar(str(exc), is_error=True)

    def open_ds_demo(self) -> None:
        app = MDApp.get_running_app()
        app.previous_screen = "approver_home"
        self.manager.current = "ds_demo"

    def logout(self) -> None:
        MDApp.get_running_app().current_user = None
        self.manager.current = "login"


class DsDemoScreen(MDScreen):
    """Live Data Structures & Algorithms inspector for the college viva."""

    def on_enter(self, *args) -> None:
        self.refresh_demo()

    def refresh_demo(self) -> None:
        app = MDApp.get_running_app()
        service: LeaveService = app.service

        # 1. Priority Heap (ADV001 + HOD001)
        heap_lines = []
        for adv_id, pq in service.advisor_priority_queues.items():
            for rank, seq, req in pq.to_debug_entries():
                heap_lines.append(
                    f"[{adv_id}] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})"
                )
        for rank, seq, req in service.hod_priority_queue.to_debug_entries():
            heap_lines.append(
                f"[HOD] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})"
            )
        self.ids.demo_heap_lbl.text = "\n".join(heap_lines) or "(Heap is empty)"

        # 2. FIFO Queue
        fifo_lines = []
        for adv_id, fq in service.advisor_fifo_queues.items():
            for req in fq.to_list():
                fifo_lines.append(f"[{adv_id}] {req.request_id} ({req.leave_type})")
        for req in service.hod_fifo_queue.to_list():
            fifo_lines.append(f"[HOD] {req.request_id} ({req.leave_type})")
        self.ids.demo_fifo_lbl.text = "\n".join(fifo_lines) or "(FIFO Queue is empty)"

        # 3. Two-Stack Undo/Redo + Recently Viewed Stack
        snap = service.undo_redo.snapshot()
        undo_txt = [f"{a.request_id}:{a.decision}" for a in snap["undo"]]
        redo_txt = [f"{a.request_id}:{a.decision}" for a in snap["redo"]]
        recent_txt = service.recently_viewed.to_list()
        self.ids.demo_stacks_lbl.text = (
            f"Undo Stack (top last): {undo_txt or '[]'}\n"
            f"Redo Stack (top last): {redo_txt or '[]'}\n"
            f"Recently Viewed Stack: {recent_txt or '[]'}"
        )

        # 4. Linked List (ApprovalChain)
        all_reqs = list(service.requests_by_id.values())
        chain_lines = [
            f"{r.request_id} ({r.num_days}d): {r.approval_chain}" for r in all_reqs[:5]
        ]
        self.ids.demo_chain_lbl.text = "\n".join(chain_lines) or "(No requests)"

    def go_back(self) -> None:
        app = MDApp.get_running_app()
        target = getattr(app, "previous_screen", "login") or "login"
        self.manager.current = target
