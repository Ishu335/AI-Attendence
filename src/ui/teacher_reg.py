import streamlit as st


def access_layout():
    st.html("""
    <style>
    .stApp .block-container { max-width: 43rem; }
    .st-key-teacher_access, .st-key-student_access {
        padding: clamp(.75rem, 3vw, 1.4rem);
        border-radius: 1rem;
    }
    </style>
    """)
