"""Student reporting: live AI preview, similar-complaint check, validated submission."""
import sqlite3

import streamlit as st

from campuspulse import config, db, triage
from campuspulse.similarity import find_similar
from campuspulse.ui import theme
from campuspulse.validation import ValidationError, clean_line

AI_OPTION = "Use AI suggestion"
FORM_KEYS = ("r_title", "r_desc", "r_location", "r_detail", "r_reporter", "r_category")
FORM_FIELDS = {"title": "Title", "description": "Description", "location": "Location", "reporter": "Your name"}


def _location_text(location: str, detail: str) -> str:
    detail = clean_line(detail)
    return f"{location} - {detail}" if detail else location


def _submit() -> None:
    """Button callback: runs before the page re-renders, so widget state can be reset safely."""
    ss = st.session_state
    title = ss.get("r_title", "")
    desc = ss.get("r_desc", "")
    loc_text = _location_text(ss.get("r_location", config.LOCATIONS[0]), ss.get("r_detail", ""))
    reporter = ss.get("r_reporter", "")
    choice = ss.get("r_category", AI_OPTION)

    analysis = triage.analyze(title, desc)
    if choice == AI_OPTION:
        category = analysis.category
        source = analysis.category_source
        reasons = list(analysis.reasons)
    else:
        category = choice
        source = f"Manual selection (AI suggested {analysis.category})"
        reasons = list(analysis.reasons) + [f"[Rule-based] Reporter chose {category} manually."]

    try:
        row = db.submit_issue(
            title=title,
            description=desc,
            location=loc_text,
            reporter=reporter,
            category=category,
            priority=analysis.priority,
            department=config.DEPARTMENT_BY_CATEGORY[category],
            ai_source=source,
            ai_reasons=reasons,
            ai_confidence=analysis.ml_confidence,
        )
    except ValidationError as exc:
        ss["report_errors"] = exc.errors
        ss["report_success"] = None
        return
    except db.DuplicateSubmissionError as exc:
        ss["report_errors"] = {"__form__": str(exc)}
        ss["report_success"] = None
        return
    except sqlite3.Error:
        ss["report_errors"] = {"__form__": "The report could not be saved because of a database error. Please try again."}
        ss["report_success"] = None
        return

    ss["report_errors"] = {}
    ss["report_success"] = {
        "reference": row["reference"],
        "category": row["category"],
        "priority": row["priority"],
        "department": row["department"],
    }
    for key in FORM_KEYS:
        ss.pop(key, None)


def _show_feedback() -> None:
    success = st.session_state.get("report_success")
    if success:
        st.success(
            f"Report submitted as {success['reference']}. It is now in the admin queue as "
            f"{success['priority']} priority for {success['department']}. "
            "Track it any time from My complaints.",
            icon=":material/check_circle:",
        )
    errors = st.session_state.get("report_errors") or {}
    if "__form__" in errors:
        st.warning(errors["__form__"], icon=":material/info:")
    for field, label in FORM_FIELDS.items():
        if field in errors:
            st.error(f"{label}: {errors[field]}")


def _preview(title: str, desc: str, loc_text: str) -> None:
    if len(title.strip()) < 3 or len(desc.strip()) < 3:
        with theme.card("How triage works", "Start typing a title and description to see the AI analysis"):
            steps = [
                ("Keyword rules", "Scan the text for category and urgency terms. Every match is shown."),
                ("ML classifier", "A scikit-learn text model gives a second opinion and breaks ties."),
                ("Admin review", "Critical or unclear reports are flagged for a human to confirm."),
            ]
            for name, body in steps:
                st.markdown(f"**{name}**  \n<span class='muted'>{body}</span>", unsafe_allow_html=True)
                st.write("")
        return

    analysis = triage.analyze(title, desc)
    with theme.card("AI analysis", "Suggested before you submit"):
        st.markdown(
            '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px">'
            f'{theme.badge(analysis.category, "#7DD3FC")}'
            f'{theme.priority_badge(analysis.priority)}'
            f'{theme.badge(analysis.department, "#B9CCFF")}</div>'
            f'<div class="muted" style="font-size:.82rem;margin-top:8px">Decided by: {theme.esc(analysis.category_source)}'
            f' · Priority is rule-based</div>',
            unsafe_allow_html=True,
        )
        if analysis.needs_review:
            st.info("This report will be flagged for administrator review.", icon=":material/rate_review:")
        with st.expander("Why this suggestion?", expanded=True):
            st.markdown(theme.reasons_html(analysis.reasons), unsafe_allow_html=True)
        if analysis.ml_probabilities:
            with st.expander("Classifier confidence"):
                st.markdown(theme.probability_rows(analysis.ml_probabilities), unsafe_allow_html=True)

    matches = find_similar(title, desc, loc_text, db.open_issues_for_similarity())
    with theme.card("Similar existing complaints",
                    "Check these first. You may be able to track an existing report instead."):
        if not matches:
            st.caption("No similar complaints found.")
        for m in matches:
            st.markdown(
                f'<div class="feed-row"><div class="feed-dot"></div><div>'
                f'<div class="feed-text"><span class="ref">{theme.esc(m.reference)}</span> {theme.esc(m.title)}</div>'
                f'<div class="feed-meta">{theme.status_badge(m.status)} &nbsp; Match {m.score:.0%} · {theme.esc(m.reason)}</div>'
                '</div></div>',
                unsafe_allow_html=True,
            )


def render() -> None:
    theme.page_header(
        "Student portal",
        "Report a campus issue",
        "Describe the problem in plain language. CampusPulse suggests a category, a priority and the "
        "team that should handle it, and shows you explanations you can check.",
    )
    _show_feedback()

    left, right = st.columns([1.05, 1])
    with left:
        with theme.card("New complaint", "Fields marked as required must be completed before you submit"):
            title = st.text_input("Title *", max_chars=config.TITLE_MAX, key="r_title",
                                  placeholder="e.g. Wi-Fi not working in the library")
            desc = st.text_area("Description *", max_chars=config.DESC_MAX, height=150, key="r_desc",
                                placeholder="What happened, since when, and where exactly?")
            c1, c2 = st.columns(2)
            with c1:
                location = st.selectbox("Building or area *", config.LOCATIONS, key="r_location")
            with c2:
                st.text_input("Room or detail", max_chars=config.LOCATION_MAX, key="r_detail",
                              placeholder="e.g. Room 204, near the stairs")
            c3, c4 = st.columns(2)
            with c3:
                st.text_input("Your name *", max_chars=config.NAME_MAX, key="r_reporter",
                                         placeholder="As you would like it shown")
            with c4:
                st.selectbox("Category", [AI_OPTION] + list(config.ALL_CATEGORIES), key="r_category",
                             help="Keep the AI suggestion, or choose a category yourself.")
            st.button("Submit report", type="primary", use_container_width=True,
                      on_click=_submit, key="r_submit")
            st.caption("Submitting the same report twice from the same name within 24 hours is blocked.")

    loc_text = _location_text(location, st.session_state.get("r_detail", ""))
    with right:
        _preview(title or "", desc or "", loc_text)
