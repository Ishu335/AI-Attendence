import base64
from pathlib import Path

import streamlit as st

from src.components.footer import footer_home
from src.components.header import brand_header


ROOT = Path(__file__).resolve().parents[2]


def home_screen():
    st.html(ROOT / "src" / "ui" / "home.css")
    brand_header()
    with st.container(key="portal_picker"):
        teacher, student = st.columns(2, gap="large")
        with teacher:
            portal_card("Teacher", "teacher", "Manage subjects, take attendance, and review records.")
        with student:
            portal_card("Student", "student", "Join subjects and view your attendance.")
    footer_home()


def portal_card(label, role, description):
    image = base64.b64encode((ROOT / "img" / f"{role}.png").read_bytes()).decode("ascii")
    with st.container(key=f"portal_{role}"):
        st.html(
            f'<h2 class="vv-portal-title">{label}</h2>'
            f'<p class="vv-portal-description">{description}</p>'
            f'<img class="vv-portal-image" src="data:image/png;base64,{image}" alt="">'
        )
        if st.button(
            f"{label} Portal", icon=":material/arrow_forward:",
            key=f"open_{role}", type="primary", width="stretch",
        ):
            st.session_state.login_state = role
            st.rerun()
