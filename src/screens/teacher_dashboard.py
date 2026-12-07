import streamlit as st

from src.components.attendace_result_dialog import clear_attendance_review
from src.components.subject_dialog import get_teacher_subject
from src.components.tacher_tab import (
    tacher_tab_atake_attendance,
    tacher_tab_attendance_records,
    tacher_tab_manage_subjects,
)
from src.ui.dashboard import dashboard_header, dashboard_metrics


def teacher_dashboard_fun():
    teacher = st.session_state.teacher_data
    dashboard_header("Teacher", teacher.get("name"), logout_teacher)
    with st.spinner("Loading your subjects"):
        subjects = get_teacher_subject(teacher["teacher_id"])
    dashboard_metrics([
        ("menu_book", "Subjects", len(subjects)),
        ("group", "Total enrollments", sum(subject["total_students"] for subject in subjects)),
        ("event_available", "Recorded sessions", sum(subject["total_classes"] for subject in subjects)),
    ])

    pages = {
        "take_attendance": ("Take Attendance", ":material/fact_check:"),
        "manage_subjects": ("Manage Subjects", ":material/menu_book:"),
        "attendance_records": ("Attendance Records", ":material/history:"),
    }
    current = st.session_state.get("current_teacher_tab", "take_attendance")
    for column, (page, (label, icon)) in zip(st.columns(3), pages.items()):
        if column.button(label, icon=icon, width="stretch", type="primary" if page == current else "secondary"):
            st.session_state.current_teacher_tab = page
            st.rerun()

    if current == "attendance_records":
        tacher_tab_attendance_records()
    elif current == "manage_subjects":
        tacher_tab_manage_subjects(subjects)
    else:
        tacher_tab_atake_attendance(subjects)


def logout_teacher():
    clear_attendance_review()
    st.session_state.pop("current_teacher_tab", None)
    st.session_state.is_logged_in = False
    del st.session_state.teacher_data
