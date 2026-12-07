from uuid import uuid4

import pandas as pd
import streamlit as st

from src.database.db import create_attendance


def stage_attendance(subject_id, rows, logs):
    session_id = str(uuid4())
    for log in logs:
        log["session_id"] = session_id
    st.session_state.pending_attendance = (subject_id, session_id, rows, logs)


def attendace_result_dialog():
    _, session_id, rows, logs = st.session_state.pending_attendance
    st.write("Review attendance before confirming. Select a status for each student.")
    review = pd.DataFrame(rows).astype({"Status": "string"})
    reviewed_rows = st.data_editor(
        review,
        column_config={
            "Status": st.column_config.SelectboxColumn("Status", options=["Present", "Absent"]),
        },
        disabled=["Name", "ID", "Source"],
        hide_index=True,
        width="stretch",
        key=f"attendance_review_{session_id}",
    )

    cancel, confirm = st.columns(2)
    if cancel.button("Discard", width="stretch"):
        clear_attendance_review()
        st.rerun()

    if confirm.button("Confirm and Save", width="stretch", type="primary"):
        if not reviewed_rows["Status"].isin(["Present", "Absent"]).all():
            st.warning("Set a status for every student before saving.")
            return
        statuses = reviewed_rows.set_index("ID")["Status"].eq("Present").to_dict()
        reviewed_logs = [dict(log, is_present=statuses[log["student_id"]]) for log in logs]
        try:
            create_attendance(reviewed_logs)
        except Exception:
            st.error("Could not save attendance. Your review is still available to retry.")
            return
        clear_attendance_review()
        st.toast("Attendance saved")
        st.rerun()


def clear_attendance_review():
    st.session_state.pop("pending_attendance", None)
    st.session_state.pop("attendance_images", None)
