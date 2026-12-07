import streamlit as st

from src.database.db import enroll_student_to_subject, find_join_subject, get_student_subjects


def clear_join_code():
    st.query_params.pop("join-code", None)


@st.dialog("Quick Enrollment", on_dismiss=clear_join_code)
def auto_enroll_dialog(subject_code):
    student_id = st.session_state.student_data["student_id"]
    subject = find_join_subject(subject_code)
    if subject is None:
        st.error("Subject code not found or ambiguous. Ask your teacher for the current code.")
        if st.button("Close"):
            clear_join_code()
            st.rerun()
        return

    subject_id = subject["subject_id"]
    if any(row["subject_id"] == subject_id for row in get_student_subjects(student_id)):
        st.info("You are already enrolled.")
        if st.button("Got It"):
            clear_join_code()
            st.rerun()
        return

    st.write(f"Would you like to enroll in {subject['name']}?")
    cancel, confirm = st.columns(2)
    if cancel.button("No"):
        clear_join_code()
        st.rerun()
    if confirm.button("Yes", type="primary"):
        enroll_student_to_subject(student_id, subject_id)
        clear_join_code()
        st.toast("Joined successfully")
        st.rerun()
