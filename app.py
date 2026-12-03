"""CampusPulse AI - campus issue reporting and triage.

Run locally:  streamlit run app.py
"""
import sqlite3

import streamlit as st

from campuspulse import db, seed
from campuspulse.ui import cache, theme
from campuspulse.views import about, admin, dashboard, report, tracking

st.set_page_config(
    page_title="CampusPulse AI",
    page_icon=":material/shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "Dashboard": dashboard.render,
    "Report an issue": report.render,
    "My complaints": tracking.render,
    "Admin console": admin.render,
    "About and method": about.render,
}


@st.cache_resource(show_spinner=False)
def _seed_demo_once() -> bool:
    """On the first launch of an empty database, add illustrative demo reports."""
    seed.seed_if_empty()
    return True


def _sidebar() -> str:
    with st.sidebar:
        theme.brand_block()
        page = st.radio("Navigate", list(PAGES), key="nav", label_visibility="collapsed")
        st.write("")
        try:
            open_count = int(db.list_issues(status="Pending").shape[0] + db.list_issues(status="In Progress").shape[0])
        except sqlite3.Error:
            open_count = None
        if open_count is not None:
            st.markdown(
                f'<div class="cp-card tight" style="padding:14px 16px">'
                f'<div class="kpi-label">Open complaints</div>'
                f'<div style="font-size:1.6rem;font-weight:700;margin-top:4px">{open_count}</div>'
                f'<div class="kpi-hint">Pending or in progress right now</div></div>',
                unsafe_allow_html=True,
            )
        st.markdown(
            '<div class="nav-foot">Demo records are labelled and can be reset from the admin console. '
            'Real reports are never removed by the reset.<br>Triage is explainable keyword rules with an '
            'ML second opinion. Priorities must be confirmed by an administrator.</div>',
            unsafe_allow_html=True,
        )
    return page


def main() -> None:
    theme.inject_css()
    try:
        db.init_db()
        _seed_demo_once()
        cache.classifier_ready()
    except sqlite3.Error as exc:
        st.error(f"The database could not be opened: {exc}. Check that the folder is writable.")
        st.stop()

    page = _sidebar()
    try:
        PAGES[page]()
    except sqlite3.Error as exc:
        st.error(f"A database error occurred: {exc}")
    except Exception as exc:  # noqa: BLE001 - keep the app usable and show the cause
        st.error("Something went wrong while showing this page. Please try again.")
        with st.expander("Technical details"):
            st.code(repr(exc))


main()
