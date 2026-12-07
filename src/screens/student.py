import numpy as np
import streamlit as st
from PIL import Image

from src.components.auto_enroll_dialog import auto_enroll_dialog
from src.components.header import brand_header
from src.database.db import create_student, get_face_candidates, get_student_profile
from src.pipline.face_pipeline import check_face, match_face
from src.pipline.voice_pipeline import get_voice_embedding
from src.screens.student_dashboard import student_dashboard
from src.ui.teacher_reg import access_layout


def student_screen(join_code=None):
    if "student_data" in st.session_state:
        student_dashboard()
        if join_code:
            auto_enroll_dialog(join_code)
        st.stop()

    access_layout()
    if st.button("Back to home", icon=":material/arrow_back:"):
        st.query_params.pop("join-code", None)
        st.session_state.login_state = None
        st.rerun()
    brand_header()

    with st.container(border=True, key="student_access"):
        st.header("Student sign-in")
        st.caption("Allow camera access, face the camera in good light, and take a photo.")
        if join_code:
            st.info("You can join the subject after signing in or creating a profile.")
        photo = st.camera_input("Take a photo")
        if photo is None:
            return

        image = np.array(Image.open(photo).convert("RGB"))[:, :, ::-1].copy()
        with st.spinner("Checking your photo"):
            faces = check_face(image)
            if len(faces) == 1:
                face = faces[0].embedding
                student_id = match_face(face, get_face_candidates())
            else:
                st.warning("No face found. Try again in better light." if not faces else
                           "More than one face was found. Take a photo with only you in the frame.")
                return

        if student_id is None:
            st.info("We couldn’t match this photo to a student profile. Retake the photo or create a profile below.")
            show_registration(face)
        else:
            student = get_student_profile(student_id)
            if student:
                sign_in_student(student)
            st.error("Your profile could not be loaded. Please try again.")


def show_registration(face_embedding):
    st.subheader("Create a student profile")
    if face_embedding is None:
        st.warning("Take another photo to create your profile.")
        return

    with st.form("student_registration"):
        name = st.text_input("Full name")
        st.caption("A voice sample is optional and enables voice attendance.")
        audio = st.audio_input("Record a voice sample")
        submitted = st.form_submit_button("Create profile", type="primary", width="stretch")

    if not submitted:
        return
    if not name.strip():
        st.warning("Enter your full name.")
        return

    with st.spinner("Creating your profile"):
        voice = get_voice_embedding(audio.getvalue()) if audio else None
        if audio and voice is None:
            st.warning("Try recording again or remove the sample to continue without voice attendance.")
            return
        response = create_student(name.strip(), face_embedding=face_embedding.tolist(), voice_embedding=voice)
    if response:
        sign_in_student(response[0])
    st.error("Your profile could not be created. Please try again.")


def sign_in_student(profile):
    st.session_state.is_logged_in = True
    st.session_state.user_role = "student"
    st.session_state.student_data = {"student_id": profile["student_id"], "name": profile["name"]}
    st.rerun()
