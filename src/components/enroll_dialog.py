import streamlit as st

from src.database.db import enroll_student_to_subject, find_join_subject, get_student_subjects


@st.dialog("Enroll in Subject")
def enroll_dialog():
    code = st.text_input("Subject code", placeholder="CS1010")
    if not st.button("Enroll", disabled=not code.strip()):
        return
    subject = find_join_subject(code)
    if subject is None:
        st.warning("Subject code not found or ambiguous. Ask your teacher for the current code.")
        return
    student_id = st.session_state.student_data["student_id"]
    subject_id = subject["subject_id"]
    if any(row["subject_id"] == subject_id for row in get_student_subjects(student_id)):
        st.info("You are already enrolled.")
        return
    enroll_student_to_subject(student_id, subject_id)
    st.toast("Successfully enrolled")
    st.rerun()
