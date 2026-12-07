from src.components.subject_dialog import create_subject_dialog
from src.components.subject_card import subject_card
from src.components.share_subject_dialog import share_subject_dialog
from src.components.add_photos_dialog import add_photos_dialog
from src.pipline.face_pipeline import check_face, match_face
from src.database.instance_db import supabase
from src.components.attendace_result_dialog import attendace_result_dialog, stage_attendance
from src.database.db import get_attendance_for_teacher
import streamlit as st #type: ignore
import numpy as np
from datetime import datetime, timezone
import pandas as pd

def tacher_tab_attendance_records():
    st.subheader("Attendance records")

    teacher_id = st.session_state.teacher_data['teacher_id']
    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.info("Saved attendance sessions will appear here.")
        return

    data = []
    for r in records:
        ts = r.get('timestamp')
        data.append(
            {
                'session': r.get('session_id') or ts or str(r['id']),
                'Time': datetime.fromisoformat(ts).strftime("%Y-%m-%d %I:%M %p") if ts else "N/A",
                'Subject': r['subjects']['name'],
                'Subject Code': r['subjects']['subject_code'],
                'is_present': bool(r.get('is_present', False))
            }
        )

    df = pd.DataFrame(data)
    summary = (
        df.groupby(['session', 'Time', 'Subject', 'Subject Code'])
        .agg(
            Present_Count=('is_present', 'sum'),
            Total_Count=('is_present', 'count')
        )
        .reset_index()
    )

    summary['Attendance Stats'] = (
        "✔️ " + summary['Present_Count'].astype(str) +
        " / " + summary['Total_Count'].astype(str) + " Students"
    )

    display_df = (
        summary.sort_values(by='Time', ascending=False)
        [['Time', 'Subject', 'Subject Code', 'Attendance Stats']]
    )
    st.dataframe(display_df, width='stretch', hide_index=True)

    
def tacher_tab_atake_attendance(subjects):
    st.subheader("Take attendance")

    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images=[]

    if not subjects:
        st.warning("You haven't created any subject yet")
        if st.button("Create your first subject", icon=":material/add:", type="primary"):
            create_subject_dialog(st.session_state.teacher_data["teacher_id"])
        return
    subjects_options={s['subject_id']: f"{s['name']} ({s['section']}) · {s['subject_code']}" for s in subjects}
    pending = st.session_state.get("pending_attendance")

    if pending is not None:
        st.subheader("Review attendance")
        st.caption(f"Subject: {subjects_options.get(pending[0], pending[0])}")
        attendace_result_dialog()
        return

    select_subject_id = st.selectbox("Subject", options=list(subjects_options), format_func=subjects_options.get)
    st.caption("Choose classroom photos or record the roll call. You’ll review the results before saving.")
    photos, voice = st.columns(2)
    if photos.button("Add classroom photos", icon=":material/add_a_photo:", width="stretch"):
        add_photos_dialog()
    if voice.button("Record voice attendance", icon=":material/mic:", width="stretch"):
        from src.components.dialog_voice_attendance import voice_attendance_dialog
        voice_attendance_dialog(select_subject_id)

    if not st.session_state.attendance_images:
        return

    # Photos Preview 4x4 grid
    if st.session_state.attendance_images:
        st.subheader('Classroom photos')
        gallery_cols=st.columns(4)

        for idex,img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idex%4]:
                st.image(img,width='stretch',caption=f'Photo{idex+1}')
    has_photos=bool(st.session_state.attendance_images)
    c2, c1 = st.columns(2)
    with c1:
        if st.button('Clear all photos',width='content',type='tertiary',icon=':material/delete:',disabled=not has_photos):
            st.session_state.attendance_images=[]
            st.rerun()
    
    with c2:
        
        if st.button("Run Face Analysis",width='stretch',icon=":material/analytics:",type="primary"):
            with st.spinner("Scanning Classroom Images..."):
                enrolled_res = (
                    supabase.table("subject_students")
                    .select("students(student_id,name,face_embedding)")
                    .eq("subject_id", select_subject_id)
                    .execute()
                )

                students = {
                    row["students"]["student_id"]: row["students"]
                    for row in enrolled_res.data if row.get("students")
                }
                if not students:
                    st.warning("No students are enrolled in this subject.")
                    return
                candidates = {
                    student_id: student["face_embedding"]
                    for student_id, student in students.items() if student["face_embedding"]
                }
                all_detected_id = {}
                for idx, img in enumerate(st.session_state.attendance_images, start=1):
                    image_bgr = np.array(img.convert("RGB"))[:, :, ::-1].copy()
                    for face in check_face(image_bgr):
                        student_id = match_face(face.embedding, candidates)
                        if student_id is not None:
                            all_detected_id.setdefault(student_id, set()).add(idx)

                # Generate attendance
                results = []
                attendance_to_logs = []

                current_timestamp = datetime.now(timezone.utc).isoformat()

                for student_id, student in students.items():
                    sources = sorted(all_detected_id.get(student_id, ()))

                    is_present = len(sources) > 0

                    results.append({
                        "Name": student["name"],
                        "ID": student["student_id"],
                        "Source": ", ".join(f"Photo {idx}" for idx in sources) or "No match",
                        "Status": "Present" if is_present else "Absent" if student_id in candidates else None,
                    })
                    attendance_to_logs.append({
                        "student_id": student["student_id"],
                        "subject_id": select_subject_id,
                        "timestamp": current_timestamp,
                        "is_present": is_present,
                    })

                if results:
                    stage_attendance(select_subject_id, results, attendance_to_logs)
                    st.rerun()

                        

                        
def tacher_tab_manage_subjects(subjects):
    teacher_id = st.session_state.teacher_data["teacher_id"]
    heading, action = st.columns([3, 2], vertical_alignment="center")
    heading.subheader("Manage subjects")
    if action.button("Create New Subject", type="primary", icon=":material/add:", width="stretch"):
        create_subject_dialog(teacher_id)

    if not subjects:
        st.info("Create a subject to start sharing enrollment links and recording attendance.")
        return

    columns = st.columns(2)
    for index, subject in enumerate(subjects):
        with columns[index % 2]:
            subject_card(
                subject["name"], subject["subject_code"], subject["section"],
                [("students", subject["total_students"]), ("sessions", subject["total_classes"])],
                lambda: share_subject_action(subject),
                subject_id=subject["subject_id"],
            )


def share_subject_action(subject):
    if st.button("Share enrollment link", icon=":material/share:", key=f"share_{subject['subject_id']}"):
        share_subject_dialog(subject["name"], subject["subject_code"])
