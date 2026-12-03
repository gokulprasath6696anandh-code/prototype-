"""Method, architecture and limitations: the page judges and users read to trust the system."""
import streamlit as st

from campuspulse import __version__, db
from campuspulse.ui import theme


def render() -> None:
    theme.page_header(
        "Method and transparency",
        "How CampusPulse decides",
        "Every suggestion is explainable. This page describes exactly what the system does, what it does not do, "
        "and what would be needed before real deployment.",
    )
    left, right = st.columns(2)
    with left:
        with theme.card("Problem", "Campus issues are reported through scattered channels"):
            st.write("Wi-Fi outages, faulty equipment, leaks and cleanliness problems reach different people through "
                     "different channels. Nobody sees the whole picture, and responsibility is unclear.")
        with theme.card("Solution", "One platform for students and administrators"):
            st.write("Students submit structured reports with a suggested category, priority and team. "
                     "Administrators triage, assign, update status and track resolution from one console.")
    with right:
        with theme.card("Triage pipeline", "Rules first, ML as a second opinion"):
            st.markdown(theme.reasons_html([
                "[Rule-based] Priority is always decided by transparent keyword severity: Critical, High, Low, else Medium.",
                "[Rule-based] Category is chosen from keyword matches. Generic words count half, so 'wifi' beats 'lab'.",
                "[ML] A TF-IDF + logistic regression classifier is consulted when no keyword matches or when keywords tie.",
                "[ML] Its disagreement with the keyword result is shown to the administrator as a review flag.",
            ]), unsafe_allow_html=True)
        with theme.card("Similar complaints", "Word overlap blended with character similarity"):
            st.write("Each new report is compared with recent complaints. Shared terms and the same location raise the "
                     "score. Matches appear before submission and in the admin console as possible duplicates.")

    left, right = st.columns(2)
    with left:
        with theme.card("Data safety", "Built to avoid accidental loss"):
            st.markdown(
                "- Every SQL statement is parameterised. Search input is escaped and never concatenated.\n"
                "- Duplicate reports from the same name within 24 hours are blocked.\n"
                "- Demo rows are flagged, so a reset removes only demo data.\n"
                "- Schema upgrades are additive. Existing records are kept.\n"
                "- Every status and assignment change is written to an activity log."
            )
    with right:
        with theme.card("Limitations", "What this prototype does not do"):
            st.markdown(
                "- The admin gate is a shared prototype passcode, not user accounts or role-based access.\n"
                "- The ML model is trained on a small synthetic dataset. It is not a validated campus model.\n"
                "- Priority is rule-based and is not learned from outcomes.\n"
                "- There are no notifications, file uploads or SLA timers yet.\n"
                "- Demo data is illustrative and must not be used as real campus records."
            )

    with theme.card("Architecture", "Small, testable modules with no business logic in the UI"):
        st.markdown(
            "- `campuspulse/validation.py`: input cleaning and rules\n"
            "- `campuspulse/triage.py`: keyword rules and the hybrid decision\n"
            "- `campuspulse/ml.py`: scikit-learn classifier and evaluation\n"
            "- `campuspulse/similarity.py`: similar-complaint search\n"
            "- `campuspulse/db.py`: SQLite schema, migrations, queries and activity log\n"
            "- `campuspulse/stats.py`: dashboard calculations\n"
            "- `campuspulse/seed.py`: demo data and safe reset\n"
            "- `campuspulse/ui/` and `campuspulse/views/`: Streamlit presentation layer"
        )
    st.caption(f"CampusPulse AI v{__version__} · "
               f"{db.total_count()} complaints in this database")
