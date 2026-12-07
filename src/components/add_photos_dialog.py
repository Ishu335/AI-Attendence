import streamlit as st
from PIL import Image


@st.dialog("Add classroom photos")
def add_photos_dialog():
    st.caption("Use clear photos where students’ faces are visible.")
    source = st.radio("Photo source", ["Upload files", "Use camera"], horizontal=True)
    if source == "Upload files":
        photos = st.file_uploader(
            "Classroom photos", type=["jpg", "jpeg", "png"], accept_multiple_files=True,
        )
    else:
        photo = st.camera_input("Take a classroom photo")
        photos = [photo] if photo else []

    if st.button("Add to attendance", type="primary", width="stretch", disabled=not photos):
        try:
            images = []
            for photo in photos:
                with Image.open(photo) as image:
                    images.append(image.convert("RGB"))
        except (OSError, ValueError):
            st.error("A photo could not be opened. Remove it and try again.")
            return

        st.session_state.attendance_images.extend(images)
        st.toast(f"Added {len(images)} " + ("photo" if len(images) == 1 else "photos"))
        st.rerun()
