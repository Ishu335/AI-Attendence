from html import escape

import streamlit as st


def subject_card(name, code, section, stats, action, *, subject_id, progress=None):
    details = "".join(
        f"<span><strong>{escape(str(value))}</strong> {escape(label)}</span>" for label, value in stats
    )
    progress_html = (
        f'<progress max="100" value="{progress}" aria-label="Attendance rate ({progress}%)"></progress>'
        if progress is not None else ""
    )
    with st.container(border=True, key=f"subject_card_{subject_id}"):
        st.html(
            f'<article class="vv-subject"><span class="vv-subject-code">{escape(str(code))}</span>'
            f'<h3>{escape(str(name))}</h3><div class="vv-subject-meta">Section {escape(str(section))}</div>'
            f'<div class="vv-subject-stats">{details}</div>{progress_html}</article>'
        )
        action()
