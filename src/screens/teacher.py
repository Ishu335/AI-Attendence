from hmac import compare_digest

import streamlit as st

from src.components.header import brand_header
from src.database.db import check_teacher_username, teacher_login, teacher_register, valid_password_length
from src.screens.teacher_dashboard import teacher_dashboard_fun
from src.ui.teacher_reg import access_layout


def teacher_screen():
    if "teacher_data" in st.session_state:
        teacher_dashboard_fun()
        return

    access_layout()
    if st.button("Back to home", icon=":material/arrow_back:"):
        st.session_state.login_state = None
        st.session_state.pop("teacher_login_type", None)
        st.rerun()
    brand_header()

    with st.container(border=True, key="teacher_access"):
        if st.session_state.get("teacher_login_type") == "register":
            teacher_register_screen()
        else:
            teacher_login_screen()


def teacher_login_screen():
    st.header("Teacher sign-in")
    with st.form("teacher_sign_in"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

    if submitted:
        if not username.strip() or not password:
            st.warning("Enter your username and password.")
        else:
            teacher = teacher_login(username.strip(), password)
            if teacher:
                st.session_state.teacher_data = teacher
                st.session_state.user_role = "teacher"
                st.session_state.is_logged_in = True
                st.rerun()
            st.error("The username or password is incorrect.")

    if st.button("Create a teacher account", width="stretch"):
        st.session_state.teacher_login_type = "register"
        st.rerun()


def teacher_register_screen():
    st.header("Create a teacher account")
    st.caption("Enter the registration code provided by your administrator.")
    with st.form("teacher_registration"):
        name = st.text_input("Full name")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        confirmation = st.text_input("Confirm password", type="password")
        code = st.text_input("Teacher registration code", type="password")
        submitted = st.form_submit_button("Create account", type="primary", width="stretch")

    if submitted:
        message = register_teacher(name.strip(), username.strip(), password, confirmation, code)
        if message:
            st.error(message)
        else:
            st.session_state.teacher_login_type = "login"
            st.toast("Account created. You can now sign in.")
            st.rerun()

    if st.button("Back to sign-in", width="stretch"):
        st.session_state.teacher_login_type = "login"
        st.rerun()


def register_teacher(name, username, password, confirmation, code):
    if not name or not username:
        return "Enter your full name and a username."
    if not valid_password_length(password):
        return "Use a password between 8 and 72 UTF-8 bytes."
    if password != confirmation:
        return "The passwords do not match."
    expected_code = st.secrets.get("TEACHER_REGISTRATION_CODE")
    if not expected_code or not compare_digest(code.encode(), expected_code.encode()):
        return "Enter a valid teacher registration code."
    if check_teacher_username(username):
        return "This username is already taken."
    try:
        teacher_register(username, password, name)
    except Exception:
        return "Your account could not be created. Please try again."
    return None
