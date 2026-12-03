"""Students follow their own complaints by name or reference ID."""
import re

import streamlit as st

from campuspulse import db
from campuspulse.ui import theme

REF_PATTERN = re.compile(r"^CP-\d{5,}$", re.IGNORECASE)


def _detail(issue: dict) -> None:
    ref = issue["reference"]
    with theme.card():
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:center">'
            f'<span class="ref">{theme.esc(ref)}</span>'
            f'<div style="display:flex;gap:8px;flex-wrap:wrap">'
            f'{theme.status_badge(issue["status"])}{theme.priority_badge(issue["priority"])}'
            f'{theme.demo_badge() if issue["is_demo"] else ""}</div></div>'
            f'<div class="card-title" style="font-size:1.25rem;margin-top:10px">{theme.esc(issue["title"])}</div>'
            f'<p style="color:#D5DDF0;line-height:1.6">{theme.esc(issue["description"])}</p>',
            unsafe_allow_html=True,
        )
        st.markdown(theme.stepper(issue["status"]), unsafe_allow_html=True)
        facts = [
            ("Location", issue["location"]),
            ("Category", issue["category"]),
            ("Assigned to", issue["department"]),
            ("Reported", issue["created_at"]),
            ("Last updated", issue.get("updated_at") or issue["created_at"]),
        ]
        cols = st.columns(len(facts))
        for col, (label, value) in zip(cols, facts):
            col.markdown(f"<div class='muted' style='font-size:.75rem;text-transform:uppercase;letter-spacing:.06em'>{label}</div>"
                         f"<div style='font-size:.92rem;margin-top:2px'>{theme.esc(value)}</div>",
                         unsafe_allow_html=True)
        st.write("")
        st.markdown("**Activity**")
        st.markdown(theme.timeline_html(db.activity_for(issue["id"])), unsafe_allow_html=True)
        if issue.get("ai_reasons"):
            with st.expander("How CampusPulse classified this report"):
                st.markdown(theme.reasons_html(issue["ai_reasons"]), unsafe_allow_html=True)


def render() -> None:
    theme.page_header(
        "Student portal",
        "Track my complaints",
        "Enter the name you reported with, or a reference ID such as CP-00012, to see live status and history.",
    )
    query = st.text_input("Name or reference ID", key="t_query", placeholder="e.g. Priya Nair or CP-00012",
                          label_visibility="collapsed")
    query = (query or "").strip()
    if not query:
        theme.empty_state("Find your complaints",
                          "Your reports appear here with their status, assigned team and full history.",
                          icon="?")
        return

    if REF_PATTERN.match(query):
        issue = db.get_by_reference(query)
        if issue is None:
            theme.empty_state("No complaint found", f"Nothing matches {query.upper()}. Check the reference ID and try again.", icon="!")
        else:
            _detail(issue)
        return

    if len(query) < 2:
        st.caption("Type at least two characters.")
        return
    issues = db.issues_for_reporter(query)
    if not issues:
        theme.empty_state("No complaints for this name",
                          "Names must match the name used when the report was submitted (letter case does not matter).",
                          icon="!")
        return

    counts = {s: sum(1 for i in issues if i["status"] == s) for s in ("Pending", "In Progress", "Resolved")}
    theme.kpi_grid([
        {"label": "Reports", "value": len(issues), "hint": f"By {issues[0]['reporter']}"},
        {"label": "Pending", "value": counts["Pending"], "hint": "Waiting for an owner"},
        {"label": "In progress", "value": counts["In Progress"], "hint": "Being handled"},
        {"label": "Resolved", "value": counts["Resolved"], "hint": "Closed out"},
    ])
    options = {i["id"]: f"{i['reference']} · {i['title']} ({i['status']})" for i in issues}
    chosen = st.selectbox("Choose a complaint", list(options), format_func=lambda k: options[k], key="t_pick")
    _detail(next(i for i in issues if i["id"] == chosen))
