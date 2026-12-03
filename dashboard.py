"""Overview dashboard: every figure is computed from the database on each run."""
import streamlit as st

from campuspulse import config, db, stats
from campuspulse.ui import charts, theme

C = config.COLORS


def render() -> None:
    theme.page_header(
        "Live overview",
        "Campus issue dashboard",
        "Every number below is recalculated from the database, so new reports and status changes "
        "show up immediately.",
    )
    df = db.list_issues()
    if df.empty:
        theme.empty_state("No complaints yet",
                          "Submit a report from the Report an issue page, or reset demo data from the Admin console.",
                          icon="+")
        return

    demo = db.demo_count()
    if demo:
        st.markdown(
            f'<div class="demo-banner">Showing {demo} illustrative demo reports alongside '
            f'{len(df) - demo} real submissions. Demo rows are labelled throughout the app.</div>',
            unsafe_allow_html=True,
        )

    s = stats.summarize(df)
    theme.kpi_grid([
        {"label": "Total complaints", "value": s["total"], "hint": "All time", "accent": C["blue"]},
        {"label": "Pending", "value": s["pending"], "hint": "Awaiting an owner", "accent": config.STATUS_COLORS["Pending"]},
        {"label": "In progress", "value": s["in_progress"], "hint": "Being worked on", "accent": config.STATUS_COLORS["In Progress"]},
        {"label": "Resolved", "value": s["resolved"], "hint": f"{s['resolution_pct']}% resolution rate", "accent": config.STATUS_COLORS["Resolved"]},
        {"label": "Open critical", "value": s["open_critical"], "hint": "Needs immediate attention", "accent": C["red"]},
        {"label": "Resolution rate", "value": f"{s['resolution_pct']}%", "hint": "Resolved ÷ total", "accent": C["violet"]},
    ])

    left, right = st.columns([1.6, 1])
    with left:
        with theme.card("Weekly submissions", "Complaints received per week over the last 8 weeks"):
            st.plotly_chart(charts.weekly_trend(stats.weekly_trend(df)), use_container_width=True,
                            config={"displayModeBar": False})
    with right:
        with theme.card("Status breakdown", "Share of complaints by workflow stage"):
            st.plotly_chart(charts.status_donut(stats.status_counts(df)), use_container_width=True,
                            config={"displayModeBar": False})

    left, right = st.columns([1.25, 1])
    with left:
        with theme.card("Category distribution", "Where complaints are coming from"):
            st.plotly_chart(charts.category_bars(stats.category_counts(df)), use_container_width=True,
                            config={"displayModeBar": False})
    with right:
        with theme.card("Priority distribution", "Triage priority assigned at submission"):
            st.plotly_chart(charts.priority_bars(stats.priority_counts(df)), use_container_width=True,
                            config={"displayModeBar": False})

    left, right = st.columns([1.25, 1])
    with left:
        with theme.card("Resolution by category", "Share of each category that has been resolved"):
            by_cat = stats.resolution_by_category(df)
            by_cat = by_cat[by_cat.total > 0].sort_values("pct", ascending=False)
            if by_cat.empty:
                st.caption("No data yet.")
            else:
                st.markdown(theme.progress_rows([
                    (r.category, r.pct, f"{r.resolved}/{r.total} · {r.pct:.0f}%") for r in by_cat.itertuples()
                ]), unsafe_allow_html=True)
    with right:
        with theme.card("Recent activity", "Latest submissions and status changes"):
            st.markdown(theme.feed_html(db.recent_activity(9)), unsafe_allow_html=True)
