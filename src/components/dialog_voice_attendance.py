from datetime import datetime, timezone

import streamlit as st

from src.components.attendace_result_dialog import stage_attendance
from src.database.instance_db import supabase
from src.pipline.voice_pipeline import process_bulk_audio


@st.dialog("Voice Attendance")
def voice_attendance_dialog(subject_id):
    st.write("Record students answering the roll call one at a time.")
    audio = st.audio_input("Record classroom audio")
    if not st.button("Analyze Audio", width="stretch", type="primary", disabled=audio is None):
        return

    with st.spinner("Processing classroom audio..."):
        response = (supabase.table("subject_students")
                    .select("students(student_id,name,voice_embedding)")
                    .eq("subject_id", subject_id).execute())
        students = {
            row["students"]["student_id"]: row["students"]
            for row in response.data if row.get("students")
        }
        if not students:
            st.warning("No students are enrolled in this subject.")
            return
        candidates = {
            student_id: student["voice_embedding"]
            for student_id, student in students.items() if student["voice_embedding"]
        }
        try:
            scores = process_bulk_audio(audio.getvalue(), candidates) if candidates else {}
        except Exception:
            st.error("Could not analyze the recording. Record clear speech and try again.")
            return

    timestamp = datetime.now(timezone.utc).isoformat()
    rows, logs = [], []
    for student_id, student in students.items():
        score = scores.get(student_id)
        rows.append({
            "Name": student["name"],
            "ID": student_id,
            "Source": f"Voice score {score:.2f}" if score is not None else "No match" if student_id in candidates else "No voice profile",
            "Status": "Present" if score is not None else None,
        })
        logs.append({"student_id": student_id, "subject_id": subject_id, "timestamp": timestamp})
    stage_attendance(subject_id, rows, logs)
    st.rerun()
