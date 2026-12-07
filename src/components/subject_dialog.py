import streamlit as st # type: ignore
from postgrest.exceptions import APIError

from src.database.db import create_subject, missing_attendance_session_column, supabase


@st.dialog("Create a subject")
def create_subject_dialog(teacher_id):
    with st.form("create_subject"):
        name = st.text_input("Subject name", placeholder="English")
        code = st.text_input("Subject code", placeholder="ENG101")
        section = st.text_input("Section", placeholder="A")
        submitted = st.form_submit_button("Create subject", type="primary")

    if not submitted:
        return
    if not all(value.strip() for value in (name, code, section)):
        st.warning("Enter a subject name, code, and section.")
        return
    try:
        create_subject(code.strip().upper(), name.strip().upper(), section.strip().upper(), teacher_id)
    except APIError as error:
        if error.code == "23505":
            st.error("This subject code is already in use. Choose another code.")
        else:
            st.error("The subject could not be saved. Please try again.")
        return
    st.toast("Subject created")
    st.rerun()


def get_teacher_subject(teacher_id):
    table = supabase.table("subjects")
    try:
        response = (table.select("*, subject_students(count), attendance_logs(session_id,timestamp)")
                    .eq("teacher_id", teacher_id).execute())
    except APIError as error:
        if not missing_attendance_session_column(error):
            raise
        response = (table.select("*, subject_students(count), attendance_logs(timestamp)")
                    .eq("teacher_id", teacher_id).execute())

    subjects = response.data

    for sub in subjects:
        # Total students
        students = sub.get("subject_students", [])
        sub["total_students"] = (
            students[0].get("count", 0) if students else 0
        )

        # Total unique attendance sessions
        attendance = sub.get("attendance_logs", [])

        unique_sessions = len(
            {
                log.get("session_id") or log.get("timestamp")
                for log in attendance
                if log.get("session_id") or log.get("timestamp")
            }
        )

        sub["total_classes"] = unique_sessions

        # Remove nested data
        sub.pop("subject_students", None)
        sub.pop("attendance_logs", None)

    return subjects


# def get_teacher_subject(teacher_id):
#     response = (
#         supabase.table("subjects")
#         .select(
#             "*, subject_students(count), attendance_logs(timestamp)"
#         )
#         .eq("teacher_id", teacher_id)
#         .execute()
#     )

#     subjects = response.data

#     for sub in subjects:

#         # Total students
#         sub["total_students"] = (
#             sub.get("subject_students", [{}])[0].get("count", 0)
#             if sub.get("subject_students")
#             else 0
#         )

#         # Total attendance sessions
#         attendance = sub.get("attendance_logs", [])

#         unique_sessions = len(
#             set(log["timestamp"] for log in attendance if log.get("timestamp"))
#         )

#         sub["total_classes"] = unique_sessions

#         # Remove nested data
#         sub.pop("subject_students", None)
#         sub.pop("attendance_logs", None)

#     return subjects
