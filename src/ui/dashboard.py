from html import escape
from pathlib import Path

import streamlit as st


STYLES = Path(__file__).with_name("dashboard.css").read_text(encoding="utf-8")


def dashboard_header(role, name, on_logout):
    st.html(f"<style>{STYLES}</style>")
    with st.container(key="dashboard_header"):
        brand, action = st.columns([4, 1], vertical_alignment="center")
        brand.html('<div class="vv-brand"><span class="material-symbols-rounded">how_to_reg</span>VisionVoice</div>')
        if action.button(
            "Logout", icon=":material/logout:", key="dashboard_logout",
            width="stretch", shortcut="control+backspace",
        ):
            on_logout()
            st.rerun()

    greeting = f"Welcome, {escape(str(name))}" if name else "Welcome"
    st.html(
        f'<section class="vv-hero"><div class="vv-role">{escape(role)} dashboard</div>'
        f'<h1>{greeting}</h1></section>'
    )


def dashboard_metrics(metrics):
    cards = []
    for icon, label, value in metrics:
        cards.append(
            f'<div class="vv-metric"><span class="material-symbols-rounded" aria-hidden="true">{escape(icon)}</span>'
            f'<div><span class="vv-metric-label">{escape(label)}</span>'
            f'<strong>{escape(str(value))}</strong></div></div>'
        )
    st.html(f'<div class="vv-metrics">{"".join(cards)}</div>')
