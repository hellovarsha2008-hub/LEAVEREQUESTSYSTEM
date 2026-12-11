"""
mobile_web_app.py
=================
Mobile-friendly Streamlit web app for the College Leave Request Processing &
Approval System. Runs over USB via `adb reverse tcp:8501 tcp:8501` directly
on the connected Android phone!
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from db.database import LeaveDatabase
from seed import seed_database
from services.leave_service import LeaveService, ValidationError

st.set_page_config(
    page_title="College Leave Portal",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="collapsed",
)


@st.cache_resource
def get_service() -> LeaveService:
    db = LeaveDatabase(Path(__file__).parent / "leave_app.db")
    seed_database(db)
    return LeaveService(db)


def init_state() -> None:
    defaults = {
        "user_id": None,
        "auth_mode": "Login",
        "prefill_email": "",
        "show_ds_demo": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


service = get_service()
init_state()

logo_path = Path(__file__).parent / "assets" / "logo.png"

# Header with College Logo
col_logo, col_title = st.columns([1, 4], vertical_alignment="center")
with col_logo:
    if logo_path.exists():
        st.image(str(logo_path), width=68, alt="College logo")
with col_title:
    st.subheader("College Leave Portal")
    st.caption("Leave Request Processing & Approval System")

# Live DS Inspector Toggle
if st.button("Live DS & Algo Inspector", icon=":material/code:", width="stretch"):
    st.session_state.show_ds_demo = not st.session_state.show_ds_demo

if st.session_state.show_ds_demo:
    with st.container(border=True):
        st.markdown("#### Live Python Data Structures")
        st.write("**1. Priority Heap (`heapq` - Medical First):**")
        heap_rows = []
        for adv_id, pq in service.advisor_priority_queues.items():
            for rank, seq, req in pq.to_debug_entries():
                heap_rows.append(
                    f"[{adv_id}] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})"
                )
        for rank, seq, req in service.hod_priority_queue.to_debug_entries():
            heap_rows.append(
                f"[HOD] rank={rank} seq={seq} -> {req.request_id} ({req.leave_type})"
            )
        st.code("\n".join(heap_rows) or "(Empty)")

        st.write("**2. FIFO Queue (`collections.deque`):**")
        fifo_rows = [
            f"[{adv_id}] {r.request_id} ({r.leave_type})"
            for adv_id, fq in service.advisor_fifo_queues.items()
            for r in fq.to_list()
        ]
        st.code("\n".join(fifo_rows) or "(Empty)")

        snap = service.undo_redo.snapshot()
        st.write("**3. Two-Stack Undo / Redo (`list`):**")
        st.code(
            f"Undo: {[f'{a.request_id}:{a.decision}' for a in snap['undo']]}\n"
            f"Redo: {[f'{a.request_id}:{a.decision}' for a in snap['redo']]}"
        )

        st.write("**4. StudentBST In-Order Traversal:**")
        st.code(", ".join(u.user_id for u in service.student_bst.inorder()))

        st.write("**5. ApprovalChain Linked List (`Advisor -> HOD`):**")
        chains = [
            f"{r.request_id}: {r.approval_chain}"
            for r in list(service.requests_by_id.values())[:5]
        ]
        st.code("\n".join(chains) or "(No requests)")

# ----------------------------------------------------------------------
# Auth: Register with Email ID + Password, then Login
# ----------------------------------------------------------------------
if st.session_state.user_id is None:
    mode = st.segmented_control(
        "Account",
        options=["Login", "Register"],
        default=st.session_state.auth_mode,
        label_visibility="collapsed",
        width="stretch",
    )
    if mode:
        st.session_state.auth_mode = mode

    if st.session_state.auth_mode == "Register":
        with st.form("register_form"):
            st.markdown("#### Register with Email ID")
            reg_name = st.text_input("Full Name")
            reg_email = st.text_input("Email ID (e.g. name@college.edu)")
            reg_pw = st.text_input("Password (min 4 chars)", type="password")
            reg_role = st.segmented_control(
                "Role", options=["Student", "Advisor", "HOD"], default="Student"
            )
            submitted = st.form_submit_button(
                "Register", type="primary", width="stretch"
            )
            if submitted:
                try:
                    new_u = service.register_user(
                        name=reg_name,
                        email=reg_email,
                        password=reg_pw,
                        role=reg_role or "Student",
                    )
                    st.session_state.prefill_email = new_u.email
                    st.session_state.auth_mode = "Login"
                    st.success(f"Registered {new_u.email}! Please log in.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))
    else:
        with st.form("login_form"):
            st.markdown("#### Login")
            ident = st.text_input(
                "Email ID (or User ID)", value=st.session_state.prefill_email
            )
            pw = st.text_input("Password (demo: pass123)", type="password")
            login_btn = st.form_submit_button(
                "Login", type="primary", width="stretch"
            )
            if login_btn:
                try:
                    user = service.authenticate(ident, pw)
                    st.session_state.user_id = user.user_id
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

        st.caption("Quick demo accounts (password: `pass123`):")
        c1, c2, c3 = st.columns(3)
        if c1.button("Student", width="stretch"):
            st.session_state.user_id = "STU001"
            st.rerun()
        if c2.button("Incharge", width="stretch"):
            st.session_state.user_id = "ADV001"
            st.rerun()
        if c3.button("HOD", width="stretch"):
            st.session_state.user_id = "HOD001"
            st.rerun()
    st.stop()

# ----------------------------------------------------------------------
# Logged-in Portal
# ----------------------------------------------------------------------
user = service.users_by_id[st.session_state.user_id]

top_left, top_right = st.columns([3, 1], vertical_alignment="center")
with top_left:
    st.markdown(f"**{user.name}** (`{user.role}`)")
with top_right:
    if st.button("Logout", width="stretch"):
        st.session_state.user_id = None
        st.rerun()

if user.role == "Student":
    st.info(f"Casual leave balance: **{user.casual_balance} / 12 days**")

    tab_history, tab_apply = st.tabs(["My Leave History", "Apply for Leave"])
    with tab_apply:
        with st.form("apply_leave_form"):
            leave_type = st.segmented_control(
                "Leave Type",
                options=["Casual", "Medical", "On-Duty"],
                default="Casual",
            )
            incharge_name = st.text_input(
                "Class Incharge Name",
                placeholder="e.g. Prof. Priya Menon",
            )
            d1, d2 = st.columns(2)
            from_d = d1.date_input("From Date", value=date.today() + timedelta(days=7))
            to_d = d2.date_input("To Date", value=date.today() + timedelta(days=8))
            reason = st.text_area("Reason")
            if st.form_submit_button("Submit Leave Request", type="primary", width="stretch"):
                try:
                    req = service.apply_leave(
                        student_id=user.user_id,
                        leave_type=leave_type or "Casual",
                        from_date_str=from_d.isoformat(),
                        to_date_str=to_d.isoformat(),
                        reason=reason,
                        class_incharge_name=incharge_name,
                    )
                    st.success(
                        f"Submitted {req.request_id} -> Class Incharge ({req.class_incharge_name}) -> HOD Approval"
                    )
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

    with tab_history:
        status_filter = st.segmented_control(
            "Filter by status",
            options=["All", "Pending", "Approved", "Rejected"],
            default="All",
        )
        sort_by = st.selectbox("Sort by", ["date", "status", "student_name"])
        history = service.get_student_history(user.user_id)
        filtered = service.filter_by_status(history, status_filter or "All")
        reqs = service.sort_requests(filtered, sort_by=sort_by, reverse=True)

        if not reqs:
            st.caption("No leave requests found.")
        for req in reqs:
            with st.container(border=True):
                st.markdown(f"**{req.request_id}** • `{req.leave_type}` • **{req.status}**")
                st.write(f"Dates: {req.from_date} to {req.to_date} ({req.num_days}d)")
                st.write(
                    f"Class Incharge: **{req.class_incharge_name}** | HOD Approval: **{req.hod_approval}**"
                )
                st.caption(f"Reason: {req.reason}")
                if req.status == "Pending":
                    if st.button("Cancel Request", key=f"cancel_{req.request_id}"):
                        try:
                            service.cancel_leave(user.user_id, req.request_id)
                            st.rerun()
                        except ValidationError as exc:
                            st.error(str(exc))

else:
    # Advisor or HOD
    if user.role == "HOD":
        stats = service.get_dashboard_stats()
        m1, m2, m3 = st.columns(3)
        m1.metric("Total", stats["total_requests"])
        m2.metric("Approved", stats["by_status"].get("Approved", 0))
        m3.metric("Peak Leave", f"{stats['peak_concurrent']} on {stats['peak_date'] or 'N/A'}")

    u_col1, u_col2 = st.columns(2)
    if u_col1.button("Undo", icon=":material/undo:", width="stretch"):
        try:
            act = service.undo_last_decision()
            st.success(f"Undid {act.decision} on {act.request_id}")
            st.rerun()
        except ValidationError as exc:
            st.warning(str(exc))
    if u_col2.button("Redo", icon=":material/redo:", width="stretch"):
        try:
            act = service.redo_last_decision()
            st.success(f"Redid {act.decision} on {act.request_id}")
            st.rerun()
        except ValidationError as exc:
            st.warning(str(exc))

    use_prio = st.toggle("Medical Priority Heap (Medical First)", value=True)
    reqs = service.get_pending_queue(user, use_priority=use_prio)

    if not reqs:
        st.success("Pending queue is empty! All caught up.")
    for req in reqs:
        with st.container(border=True):
            st.markdown(
                f"**{req.request_id}** • `{req.leave_type}` • {req.student_name} ({req.student_id})"
            )
            st.write(f"Dates: {req.from_date} to {req.to_date} ({req.num_days}d)")
            st.write(
                f"Class Incharge: **{req.class_incharge_name}** | HOD Approval: **{req.hod_approval}**"
            )
            warn = service.get_shortage_warning(req)
            if warn:
                st.warning(warn)
            st.caption(f"Reason: {req.reason}")
            rem = st.text_input("Remarks (optional)", key=f"rem_{req.request_id}")
            b1, b2 = st.columns(2)
            if b1.button("Approve", type="primary", key=f"app_{req.request_id}", width="stretch"):
                try:
                    service.process_decision(user, req.request_id, "Approved", rem)
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))
            if b2.button("Reject", key=f"rej_{req.request_id}", width="stretch"):
                try:
                    service.process_decision(user, req.request_id, "Rejected", rem)
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))
