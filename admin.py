"""Administrator console: queue, triage review, assignment, analytics and data tools."""
import hmac
import sqlite3

import streamlit as st

from campuspulse import config, db, seed, stats, triage
from campuspulse.similarity import find_similar
from campuspulse.ui import cache, charts, theme

ALL = "All"


# ---------- access gate ----------
def _login_form() -> None:
    theme.page_header(
        "Administrator",
        "Admin console",
        "Review, prioritise and assign campus complaints. Sign in with the prototype passcode to continue.",
    )
    with theme.card("Sign in", "Prototype access gate. Not production authentication."):
        with st.form("admin_login", clear_on_submit=True):
            code = st.text_input("Passcode", type="password", placeholder="Enter the admin passcode")
            ok = st.form_submit_button("Open admin console", type="primary", use_container_width=True)
        if ok:
            expected = config.get_admin_passcode().encode()
            if hmac.compare_digest(code.encode(), expected):
                st.session_state["admin_ok"] = True
                st.rerun()
            else:
                st.error("That passcode is not correct.")
        st.caption("Set the passcode with the CAMPUSPULSE_ADMIN_PASSCODE environment variable. "
                   "The default is documented in the README.")


def _sign_out() -> None:
    st.session_state["admin_ok"] = False
    for key in list(st.session_state.keys()):
        if key.startswith(("s_", "d_", "a_")):
            st.session_state.pop(key, None)


# ---------- callbacks ----------
def _save_status(issue_id: int) -> None:
    new_status = st.session_state.get(f"s_{issue_id}")
    try:
        changed = db.update_status(issue_id, new_status)
        st.toast(f"Status set to {new_status}" if changed else "Status was already set to that value",
                 icon=":material/check:")
    except (ValueError, db.NotFoundError, sqlite3.Error) as exc:
        st.toast(f"Could not update status: {exc}", icon=":material/error:")


def _assign(issue_id: int, department: str) -> None:
    try:
        changed = db.assign_department(issue_id, department)
        st.toast(f"Assigned to {department}" if changed else "Already assigned to that team",
                 icon=":material/check:")
    except (ValueError, db.NotFoundError, sqlite3.Error) as exc:
        st.toast(f"Could not assign team: {exc}", icon=":material/error:")


def _reset_demo() -> None:
    try:
        deleted, inserted = seed.reset_demo()
        st.toast(f"Replaced {deleted} demo reports with {inserted} fresh ones. Real reports were not changed.",
                 icon=":material/check:")
    except sqlite3.Error as exc:
        st.toast(f"Reset failed: {exc}", icon=":material/error:")
    st.session_state["reset_confirm"] = False


# ---------- queue ----------
def _filters() -> dict:
    f1, f2, f3, f4, f5 = st.columns([2.2, 1.1, 1.1, 1.3, 1.3])
    query = f1.text_input("Search", key="a_query", placeholder="Title, location, reference, reporter")
    status = f2.selectbox("Status", [ALL] + list(config.STATUSES), key="a_status")
    priority = f3.selectbox("Priority", [ALL] + list(config.PRIORITIES), key="a_priority")
    category = f4.selectbox("Category", [ALL] + list(config.ALL_CATEGORIES), key="a_category")
    department = f5.selectbox("Department", [ALL] + list(config.DEPARTMENTS), key="a_department")
    return {
        "query": query or None,
        "status": None if status == ALL else status,
        "priority": None if priority == ALL else priority,
        "category": None if category == ALL else category,
        "department": None if department == ALL else department,
    }


def _detail(issue: dict) -> None:
    iid = issue["id"]
    rec = triage.analyze(issue["title"], issue["description"])
    left, right = st.columns([1.45, 1])
    with left:
        with theme.card():
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center">'
                f'<span class="ref">{theme.esc(issue["reference"])}</span>'
                f'<div style="display:flex;gap:8px;flex-wrap:wrap">{theme.status_badge(issue["status"])}'
                f'{theme.priority_badge(issue["priority"])}{theme.demo_badge() if issue["is_demo"] else ""}</div></div>'
                f'<div class="card-title" style="font-size:1.2rem;margin-top:10px">{theme.esc(issue["title"])}</div>'
                f'<p style="color:#D5DDF0;line-height:1.6;white-space:pre-line">{theme.esc(issue["description"])}</p>',
                unsafe_allow_html=True,
            )
            st.markdown(theme.stepper(issue["status"]), unsafe_allow_html=True)
            facts = [("Location", issue["location"]), ("Reporter", issue["reporter"]),
                     ("Category", issue["category"]), ("Assigned to", issue["department"]),
                     ("Reported", issue["created_at"]), ("Last updated", issue.get("updated_at") or "-")]
            for row_start in (0, 3):
                cols = st.columns(3)
                for col, (label, value) in zip(cols, facts[row_start:row_start + 3]):
                    col.markdown(f"<div class='muted' style='font-size:.72rem;text-transform:uppercase;letter-spacing:.06em'>{label}</div>"
                                 f"<div style='font-size:.9rem;margin-top:2px'>{theme.esc(value)}</div>",
                                 unsafe_allow_html=True)
            st.write("")
            st.markdown("**Activity timeline**")
            st.markdown(theme.timeline_html(db.activity_for(iid)), unsafe_allow_html=True)

    with right:
        with theme.card("Update complaint", "Changes are saved to the activity log"):
            st.selectbox("Status", list(config.STATUSES), index=list(config.STATUSES).index(issue["status"]),
                         key=f"s_{iid}")
            st.button("Save status", type="primary", use_container_width=True, key=f"save_{iid}",
                      on_click=_save_status, args=(iid,))
            st.write("")
            st.selectbox("Assigned team", list(config.DEPARTMENTS),
                         index=list(config.DEPARTMENTS).index(issue["department"]), key=f"d_{iid}")
            st.button("Assign team", use_container_width=True, key=f"assign_{iid}",
                      on_click=_assign, args=(iid, st.session_state.get(f"d_{iid}", issue["department"])))

        with theme.card("AI recommendation", "Explainable rule and ML output for this report"):
            st.markdown(
                '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">'
                f'{theme.badge(rec.category, "#7DD3FC")}{theme.priority_badge(rec.priority)}'
                f'{theme.badge(rec.department, "#B9CCFF")}</div>'
                f'<div class="muted" style="font-size:.82rem">{theme.esc(rec.category_source)} · priority is rule-based</div>',
                unsafe_allow_html=True,
            )
            if rec.needs_review:
                st.warning("Flagged for review: confirm the category and priority before acting.", icon=":material/rate_review:")
            if rec.department != issue["department"]:
                st.button(f"Apply recommended team: {rec.department}", use_container_width=True,
                          key=f"apply_{iid}", on_click=_assign, args=(iid, rec.department))
            with st.expander("Reasons", expanded=True):
                st.markdown(theme.reasons_html(rec.reasons), unsafe_allow_html=True)
            if rec.ml_probabilities:
                st.markdown("**Classifier probabilities**")
                st.markdown(theme.probability_rows(rec.ml_probabilities), unsafe_allow_html=True)

        others = [c for c in db.open_issues_for_similarity() if c["id"] != iid]
        matches = find_similar(issue["title"], issue["description"], issue["location"], others, limit=3)
        with theme.card("Possible duplicates", "Similar complaints from the database"):
            if not matches:
                st.caption("No similar complaints found.")
            for m in matches:
                st.markdown(
                    f'<div class="feed-row"><div class="feed-dot"></div><div>'
                    f'<div class="feed-text"><span class="ref">{theme.esc(m.reference)}</span> {theme.esc(m.title)}</div>'
                    f'<div class="feed-meta">{theme.status_badge(m.status)} &nbsp; {m.score:.0%} · {theme.esc(m.reason)}</div>'
                    '</div></div>',
                    unsafe_allow_html=True,
                )


def _queue_tab() -> None:
    filters = _filters()
    df = db.list_issues(**filters)
    st.caption(f"{len(df)} complaint{'s' if len(df) != 1 else ''} match the current filters")
    if df.empty:
        theme.empty_state("Nothing matches these filters",
                          "Clear a filter or search term to see more complaints.", icon="?")
        return
    table = df[["reference", "title", "category", "priority", "status", "department", "location", "created_at"]]
    table = table.rename(columns={"reference": "Ref", "title": "Title", "category": "Category",
                                  "priority": "Priority", "status": "Status", "department": "Assigned team",
                                  "location": "Location", "created_at": "Reported"})
    st.dataframe(table, hide_index=True, use_container_width=True, height=min(420, 56 + 35 * len(table)))

    labels = {
        int(r.id): f"{r.reference} · {r.title} [{r.status}]" for r in df.itertuples()
    }
    chosen = st.selectbox("Open a complaint", list(labels), format_func=lambda k: labels[k], key="a_pick")
    issue = db.get_issue(chosen)
    if issue:
        _detail(issue)


# ---------- analytics ----------
def _analytics_tab() -> None:
    df = db.list_issues()
    if df.empty:
        theme.empty_state("No data to analyse yet", "Analytics appear as soon as complaints are submitted.", icon="+")
        return
    left, right = st.columns(2)
    with left:
        with theme.card("Category distribution"):
            st.plotly_chart(charts.category_bars(stats.category_counts(df)), use_container_width=True,
                            config={"displayModeBar": False})
    with right:
        with theme.card("Priority distribution"):
            st.plotly_chart(charts.priority_bars(stats.priority_counts(df)), use_container_width=True,
                            config={"displayModeBar": False})
    left, right = st.columns(2)
    with left:
        with theme.card("Resolution progress by category"):
            by_cat = stats.resolution_by_category(df)
            by_cat = by_cat[by_cat.total > 0].sort_values("pct", ascending=False)
            st.markdown(theme.progress_rows([(r.category, r.pct, f"{r.resolved}/{r.total}") for r in by_cat.itertuples()]),
                        unsafe_allow_html=True)
    with right:
        with theme.card("Classifier model card", "Scikit-learn TF-IDF + logistic regression, trained at start-up"):
            report = cache.model_report()
            theme.kpi_grid([
                {"label": "Training examples", "value": report["n_train"], "hint": f"{report['n_classes']} categories", "accent": config.COLORS["blue"]},
                {"label": "Cross-validated accuracy", "value": f"{report['cv_accuracy']:.0%}", "hint": "4-fold, on training data", "accent": config.COLORS["violet"]},
            ])
            st.caption(
                "The training set is a small, hand-written sample of campus issues, not real campus records. "
                "Treat the accuracy as an indicator for this prototype, not as a guarantee. "
                "Priority is not learned by the model; it comes from the transparent keyword rules."
            )


# ---------- data & demo ----------
def _data_tab() -> None:
    df = db.list_issues()
    real = int(len(df) - db.demo_count())
    theme.kpi_grid([
        {"label": "Real reports", "value": real, "hint": "Submitted by students", "accent": config.COLORS["green"]},
        {"label": "Demo reports", "value": db.demo_count(), "hint": "Illustrative sample data", "accent": config.COLORS["violet"]},
    ])
    left, right = st.columns(2)
    with left:
        with theme.card("Export", "Download every complaint as a CSV file"):
            st.download_button(
                "Download all complaints (CSV)",
                data=df.to_csv(index=False).encode("utf-8") if not df.empty else "".encode("utf-8"),
                file_name="campuspulse_complaints.csv",
                mime="text/csv",
                use_container_width=True,
                disabled=df.empty,
            )
    with right:
        with theme.card("Reset demo data", "Removes only rows flagged as demo data, then generates a fresh sample"):
            st.checkbox(f"I understand this deletes the {db.demo_count()} demo reports. Real reports are kept.",
                        key="reset_confirm")
            st.button("Reset demo data", type="primary", use_container_width=True,
                      disabled=not st.session_state.get("reset_confirm", False),
                      on_click=_reset_demo)


def render() -> None:
    if not st.session_state.get("admin_ok"):
        _login_form()
        return

    head_l, head_r = st.columns([4, 1])
    with head_l:
        theme.page_header("Administrator", "Admin console",
                          "Triage the queue, assign teams, move complaints through their lifecycle and review analytics.")
    with head_r:
        st.write("")
        st.button("Sign out", use_container_width=True, on_click=_sign_out)

    tab_queue, tab_analytics, tab_data = st.tabs(["Complaint queue", "Analytics", "Data and demo"])
    with tab_queue:
        _queue_tab()
    with tab_analytics:
        _analytics_tab()
    with tab_data:
        _data_tab()
