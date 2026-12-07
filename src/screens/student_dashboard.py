from collections import Counter

import pandas as pd
import streamlit as st

from src.components.enroll_dialog import enroll_dialog
from src.components.subject_card import subject_card
from src.database.db import get_student_attendance, get_student_subjects, unenroll_student_to_subject
from src.ui.dashboard import dashboard_header, dashboard_metrics


def student_dashboard():
    student = st.session_state.student_data
    student_id = student["student_id"]
    dashboard_header("Student", student.get("name"), logout_student)

    with st.spinner("Loading your attendance"):
        subjects = [row["subjects"] for row in get_student_subjects(student_id) if row.get("subjects")]
        logs = get_student_attendance(student_id)

    sessions = Counter(log["subject_id"] for log in logs)
    attended = Counter(log["subject_id"] for log in logs if log.get("is_present"))
    presence = attended.total()
    dashboard_metrics([
        ("menu_book", "Enrolled subjects", len(subjects)),
        ("event_available", "Sessions attended", f"{presence} / {len(logs)}"),
        ("monitoring", "Attendance rate", f"{presence / len(logs):.0%}" if logs else "—"),
    ])

    heading, action = st.columns([3, 2], vertical_alignment="center")
    heading.subheader("Your subjects")
    if action.button(
        "Enroll in Subject", type="primary", icon=":material/add:", width="stretch",
        disabled=bool(st.query_params.get("join-code")),
    ):
        enroll_dialog()

    if not subjects:
        st.info("Join your first subject with a code or QR link from your teacher.")
    else:
        columns = st.columns(2)
        for index, subject in enumerate(subjects):
            subject_id = subject["subject_id"]
            total, present = sessions[subject_id], attended[subject_id]
            with columns[index % 2]:
                subject_card(
                    subject["name"], subject["subject_code"], subject["section"],
                    [("sessions", total), ("attended", present)],
                    lambda: unenroll_action(student_id, subject_id),
                    subject_id=subject_id,
                    progress=round(100 * present / total) if total else None,
                )

    st.subheader("Recent attendance")
    if not logs:
        st.caption("Attendance will appear here after your teacher saves a session.")
        return

    records = pd.DataFrame([
        {
            "Subject": (log.get("subjects") or {}).get("name", "Unknown subject"),
            "Recorded": log.get("timestamp"),
            "Status": "Present" if log.get("is_present") else "Absent",
        }
        for log in logs
    ])
    records["Recorded"] = pd.to_datetime(records["Recorded"], format="ISO8601", utc=True, errors="coerce")
    st.dataframe(
        records.sort_values("Recorded", ascending=False).head(10),
        hide_index=True,
        width="stretch",
        column_config={"Recorded": st.column_config.DatetimeColumn("Recorded (UTC)", format="DD MMM YYYY, HH:mm")},
    )


def unenroll_action(student_id, subject_id):
    if st.button("Unenroll This Course", key=f"unenroll_{subject_id}"):
        unenroll_student_to_subject(student_id, subject_id)
        st.toast("Unenrolled")
        st.rerun()


def logout_student():
    st.query_params.pop("join-code", None)
    st.session_state.is_logged_in = False
    del st.session_state.student_data
