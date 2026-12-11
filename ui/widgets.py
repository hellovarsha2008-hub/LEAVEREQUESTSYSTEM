"""
ui/widgets.py
=============
Reusable KivyMD Material widgets for the Leave Request app.
- Color-coded status chips (Orange = Pending, Green = Approved, Red = Rejected)
- Touch-friendly LeaveRequestCard for portrait mobile screens
"""

from __future__ import annotations

from typing import Callable, Optional

from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel

from models.entities import LeaveRequest

# Status -> (RGBA background, RGBA text)
STATUS_COLORS: dict[str, tuple[list[float], list[float]]] = {
    "Pending": ([1.0, 0.60, 0.0, 0.18], [0.85, 0.42, 0.0, 1.0]),     # Orange
    "Approved": ([0.18, 0.68, 0.30, 0.18], [0.10, 0.50, 0.18, 1.0]), # Green
    "Rejected": ([0.88, 0.22, 0.22, 0.18], [0.75, 0.12, 0.12, 1.0]), # Red
    "Cancelled": ([0.55, 0.58, 0.62, 0.18], [0.35, 0.38, 0.42, 1.0]),# Grey
}

PRIORITY_BADGE_COLORS: dict[str, list[float]] = {
    "Medical": [0.96, 0.43, 0.25, 1.0],  # Coral-orange accent from logo
    "On-Duty": [0.08, 0.40, 0.75, 1.0],  # Deep blue from logo
    "Casual": [0.35, 0.42, 0.50, 1.0],
}


class StatusChip(MDCard):
    """Compact colour-coded pill showing Pending / Approved / Rejected / Cancelled."""

    def __init__(self, status: str, **kwargs) -> None:
        bg, fg = STATUS_COLORS.get(status, STATUS_COLORS["Cancelled"])
        super().__init__(
            size_hint=(None, None),
            height=dp(26),
            padding=(dp(10), dp(2)),
            radius=[dp(13)],
            md_bg_color=bg,
            elevation=0,
            **kwargs,
        )
        lbl = MDLabel(
            text=status.upper(),
            font_style="Caption",
            bold=True,
            theme_text_color="Custom",
            text_color=fg,
            halign="center",
            valign="center",
            adaptive_width=True,
        )
        self.width = dp(86)
        self.add_widget(lbl)


class LeaveRequestCard(MDCard):
    """Material card displaying a LeaveRequest with optional action buttons."""

    def __init__(
        self,
        req: LeaveRequest,
        mode: str = "student",  # "student" or "approver"
        warning_text: str = "",
        on_tap: Optional[Callable[[LeaveRequest], None]] = None,
        on_cancel: Optional[Callable[[LeaveRequest], None]] = None,
        on_approve: Optional[Callable[[LeaveRequest], None]] = None,
        on_reject: Optional[Callable[[LeaveRequest], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            padding=dp(14),
            spacing=dp(6),
            radius=[dp(14)],
            elevation=2,
            md_bg_color=[1, 1, 1, 1],
            **kwargs,
        )
        self.req = req
        self.bind(minimum_height=self.setter("height"))

        # Row 1: Request ID + Type + Status Chip
        top_row = MDBoxLayout(size_hint_y=None, height=dp(28), spacing=dp(8))
        type_color = PRIORITY_BADGE_COLORS.get(req.leave_type, [0.3, 0.3, 0.3, 1])
        id_lbl = MDLabel(
            text=f"{req.request_id}  •  {req.leave_type}",
            font_style="Subtitle2",
            bold=True,
            theme_text_color="Custom",
            text_color=type_color,
        )
        top_row.add_widget(id_lbl)
        top_row.add_widget(StatusChip(req.status))
        self.add_widget(top_row)

        # Row 2: Student name (for approvers) + dates + duration
        date_text = f"{req.from_date} to {req.to_date} ({req.num_days}d)"
        if mode == "approver":
            title_text = f"{req.student_name} ({req.student_id})  |  {date_text}"
        else:
            title_text = date_text
        self.add_widget(
            MDLabel(
                text=title_text,
                font_style="Body2",
                bold=True,
                size_hint_y=None,
                height=dp(22),
            )
        )

        # Row 3: Reason
        self.add_widget(
            MDLabel(
                text=f"Reason: {req.reason}",
                font_style="Caption",
                theme_text_color="Secondary",
                size_hint_y=None,
                height=dp(20),
                shorten=True,
                shorten_from="right",
            )
        )

        # Row 4: Class Incharge Name & HOD Approval columns
        self.add_widget(
            MDLabel(
                text=f"Class Incharge: {req.class_incharge_name or req.advisor_id}  |  HOD Approval: {req.hod_approval}",
                font_style="Caption",
                bold=True,
                theme_text_color="Custom",
                text_color=[0.18, 0.24, 0.30, 1.0],
                size_hint_y=None,
                height=dp(20),
            )
        )

        # Row 5: Approval Chain summary
        chain_str = " -> ".join(
            f"{n['role']}({n['status']})"
            for n in (req.approval_chain.to_list() if req.approval_chain else [])
        )
        self.add_widget(
            MDLabel(
                text=f"Flow: {chain_str}",
                font_style="Overline",
                theme_text_color="Custom",
                text_color=[0.08, 0.40, 0.75, 1.0],
                size_hint_y=None,
                height=dp(18),
            )
        )

        if warning_text:
            self.add_widget(
                MDLabel(
                    text=f"! {warning_text}",
                    font_style="Caption",
                    bold=True,
                    theme_text_color="Custom",
                    text_color=[0.85, 0.35, 0.0, 1.0],
                    size_hint_y=None,
                    height=dp(18),
                )
            )

        # Row 5: Action buttons (touch-friendly height >= 40dp)
        btn_row = MDBoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        if on_tap is not None:
            btn_row.add_widget(
                MDFlatButton(
                    text="DETAILS",
                    on_release=lambda *_: on_tap(req),
                )
            )

        if mode == "student" and req.status == "Pending" and on_cancel is not None:
            btn_row.add_widget(
                MDFlatButton(
                    text="CANCEL",
                    theme_text_color="Custom",
                    text_color=[0.80, 0.15, 0.15, 1],
                    on_release=lambda *_: on_cancel(req),
                )
            )

        if mode == "approver" and req.status == "Pending":
            if on_approve is not None:
                btn_row.add_widget(
                    MDRaisedButton(
                        text="APPROVE",
                        md_bg_color=[0.13, 0.58, 0.25, 1],
                        on_release=lambda *_: on_approve(req),
                    )
                )
            if on_reject is not None:
                btn_row.add_widget(
                    MDRaisedButton(
                        text="REJECT",
                        md_bg_color=[0.82, 0.18, 0.18, 1],
                        on_release=lambda *_: on_reject(req),
                    )
                )

        if len(btn_row.children) > 0:
            self.add_widget(btn_row)
