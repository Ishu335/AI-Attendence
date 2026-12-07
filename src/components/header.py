import base64
from pathlib import Path

import streamlit as st


LOGO = Path(__file__).resolve().parents[2] / "img" / "logo.png"


def brand_header():
    logo = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    st.html(f"""
    <div class="vv-identity">
        <img src="data:image/png;base64,{logo}" alt="">
        <div>
            <h1>VisionVoice</h1>
            <p>Smart Attendance Management System</p>
        </div>
    </div>
    """)
