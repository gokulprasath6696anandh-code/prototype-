"""Design system: global CSS plus small HTML helpers (badges, KPI cards, empty states).

All user-supplied text must go through ``esc`` before it is placed in HTML.
"""
from __future__ import annotations

import html
from contextlib import contextmanager
from typing import Iterator

import streamlit as st

from campuspulse import config

C = config.COLORS

CSS = f"""
:root {{
  --bg: {C['bg']}; --surface: {C['surface']}; --surface-2: {C['surface_2']};
  --line: {C['line']}; --text: {C['text']}; --muted: {C['muted']};
  --blue: {C['blue']}; --violet: {C['violet']}; --green: {C['green']};
  --amber: {C['amber']}; --red: {C['red']};
}}
html, body, [class*="css"], .stApp {{ font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif; }}
.stApp {{
  background:
    radial-gradient(1100px 520px at 8% -12%, rgba(91,140,255,.17), transparent 60%),
    radial-gradient(900px 480px at 100% -8%, rgba(139,92,246,.14), transparent 55%),
    var(--bg);
  color: var(--text);
}}
#MainMenu, footer, .stDeployButton {{ visibility: hidden; height: 0; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1380px; }}
section[data-testid="stSidebar"] {{ background: #0C1330; border-right: 1px solid var(--line); }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1.5rem; }}
h1, h2, h3 {{ color: var(--text); letter-spacing: -0.01em; }}
h2 {{ font-size: 1.45rem !important; font-weight: 650 !important; }}
h3 {{ font-size: 1.12rem !important; font-weight: 600 !important; }}
p, li, label, .stMarkdown {{ color: var(--text); }}
.muted {{ color: var(--muted); }}
small, .caption {{ color: var(--muted); }}

/* Brand */
.brand {{ display:flex; align-items:center; gap:12px; margin-bottom: 1.25rem; }}
.brand-mark {{ width:38px; height:38px; border-radius:12px; display:grid; place-items:center;
  background: linear-gradient(135deg, var(--blue), var(--violet)); box-shadow: 0 8px 24px rgba(91,140,255,.35); }}
.brand-mark svg {{ width:20px; height:20px; }}
.brand-name {{ font-weight:700; font-size:1.02rem; color: var(--text); line-height:1.1; }}
.brand-sub {{ font-size:.72rem; color: var(--muted); letter-spacing:.08em; text-transform:uppercase; }}

/* Hero / page header */
.page-header {{ margin: 0 0 1.4rem; }}
.eyebrow {{ display:inline-flex; align-items:center; gap:8px; font-size:.72rem; font-weight:600;
  letter-spacing:.12em; text-transform:uppercase; color:#B9CCFF; background: rgba(91,140,255,.12);
  border:1px solid rgba(91,140,255,.3); padding:5px 11px; border-radius:999px; }}
.eyebrow .dot {{ width:7px; height:7px; border-radius:50%; background: var(--green); box-shadow:0 0 0 4px rgba(52,211,153,.18); }}
.page-title {{ font-size: 2rem; font-weight: 700; margin: .75rem 0 .3rem; letter-spacing:-0.02em;
  background: linear-gradient(90deg, #FFFFFF 0%, #C7D7FF 55%, #DCCBFF 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent; }}
.page-sub {{ color: var(--muted); font-size: .98rem; max-width: 780px; margin:0; line-height:1.55; }}

/* Cards */
.cp-card {{ background: linear-gradient(165deg, rgba(24,33,68,.92), rgba(14,21,46,.94));
  border: 1px solid rgba(255,255,255,.08); border-radius: 18px; padding: 20px 22px;
  box-shadow: 0 14px 40px rgba(0,0,0,.28); transition: border-color .2s ease, transform .2s ease; }}
.cp-card:hover {{ border-color: rgba(91,140,255,.32); }}
.cp-card.tight {{ padding: 16px 18px; }}
.card-title {{ font-weight: 650; font-size: 1rem; margin: 0 0 4px; color: var(--text); }}
.card-sub {{ color: var(--muted); font-size: .85rem; margin: 0 0 12px; }}

/* KPI grid */
.kpi-grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 14px; margin-bottom: 1.2rem; }}
.kpi {{ position:relative; overflow:hidden; background: linear-gradient(165deg, rgba(24,33,68,.95), rgba(14,21,46,.95));
  border:1px solid rgba(255,255,255,.08); border-radius:18px; padding:18px 18px 16px; transition: transform .2s ease, border-color .2s ease; }}
.kpi:hover {{ transform: translateY(-2px); border-color: rgba(91,140,255,.35); }}
.kpi::before {{ content:""; position:absolute; inset:0 0 auto 0; height:3px; background: var(--accent, var(--blue)); opacity:.9; }}
.kpi-label {{ font-size:.74rem; text-transform:uppercase; letter-spacing:.09em; color: var(--muted); font-weight:600; }}
.kpi-value {{ font-size:2rem; font-weight:700; margin:8px 0 2px; color:#F4F7FF; font-variant-numeric: tabular-nums; }}
.kpi-hint {{ font-size:.8rem; color: var(--muted); }}

/* Badges */
.badge {{ display:inline-flex; align-items:center; gap:6px; font-size:.74rem; font-weight:600; padding:3px 10px;
  border-radius:999px; border:1px solid; white-space:nowrap; }}
.badge .bdot {{ width:6px; height:6px; border-radius:50%; background: currentColor; }}
.badge.demo {{ color:#C4B5FD; border-color: rgba(139,92,246,.45); background: rgba(139,92,246,.12); }}
.ref {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.8rem; color:#B9CCFF; }}

/* Feed & timeline */
.feed-item {{ display:flex; gap:12px; padding:12px 0; border-bottom:1px solid rgba(255,255,255,.06); }}
.feed-item:last-child {{ border-bottom:none; }}
.feed-dot {{ width:10px; height:10px; border-radius:50%; margin-top:6px; flex:0 0 10px; background: var(--blue);
  box-shadow: 0 0 0 4px rgba(91,140,255,.15); }}
.feed-text {{ font-size:.9rem; line-height:1.45; }}
.feed-meta {{ font-size:.76rem; color: var(--muted); margin-top:2px; }}

/* Progress */
.track {{ height:8px; border-radius:999px; background: rgba(255,255,255,.07); overflow:hidden; }}
.track > span {{ display:block; height:100%; border-radius:999px; background: linear-gradient(90deg, var(--blue), var(--violet)); }}
.stepper {{ display:grid; grid-template-columns: repeat(3, 1fr); gap:8px; margin: 6px 0 4px; }}
.step {{ text-align:center; font-size:.78rem; color: var(--muted); padding:10px 6px; border-radius:12px;
  background: rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.06); }}
.step.done {{ color:#D9E6FF; background: rgba(91,140,255,.12); border-color: rgba(91,140,255,.3); }}
.step.current {{ color:#fff; background: linear-gradient(135deg, rgba(91,140,255,.32), rgba(139,92,246,.32)); border-color: rgba(139,92,246,.5); font-weight:600; }}

/* Empty state & notices */
.empty {{ text-align:center; padding: 34px 20px; border:1px dashed rgba(255,255,255,.14); border-radius:18px;
  background: rgba(255,255,255,.02); }}
.empty .e-icon {{ width:46px; height:46px; margin: 0 auto 12px; border-radius:14px; display:grid; place-items:center;
  background: rgba(91,140,255,.12); color:#B9CCFF; }}
.empty h4 {{ margin: 0 0 6px; font-size:1rem; }}
.empty p {{ color: var(--muted); margin:0; font-size:.9rem; }}
.reason {{ font-size:.88rem; line-height:1.5; color:#D5DDF0; padding:8px 0; border-bottom:1px dashed rgba(255,255,255,.07); }}
.reason:last-child {{ border-bottom:none; }}
.tag-rule {{ color:#7DD3FC; font-weight:600; }}
.tag-ml {{ color:#C4B5FD; font-weight:600; }}
.demo-banner {{ display:flex; align-items:center; gap:10px; padding:10px 14px; border-radius:14px; margin-bottom:1rem;
  background: rgba(139,92,246,.1); border:1px solid rgba(139,92,246,.3); color:#DCCFFF; font-size:.88rem; }}

/* Buttons & inputs */
div.stButton > button, div.stDownloadButton > button {{ border-radius:12px; font-weight:600; border:1px solid rgba(255,255,255,.12);
  background: rgba(255,255,255,.04); color: var(--text); transition: all .18s ease; padding: .5rem 1rem; }}
div.stButton > button:hover, div.stDownloadButton > button:hover {{ border-color: rgba(91,140,255,.6); color:#fff; transform: translateY(-1px); }}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {{
  background: linear-gradient(135deg, var(--blue), var(--violet)); border:none; color:#fff; box-shadow: 0 10px 26px rgba(91,140,255,.28); }}
div.stButton > button[kind="primary"]:hover {{ filter: brightness(1.08); box-shadow: 0 12px 30px rgba(139,92,246,.35); }}
div[data-baseweb="input"] > div, div[data-baseweb="textarea"] > div, div[data-baseweb="select"] > div {{
  border-radius:12px !important; background: rgba(12,19,44,.75) !important; border-color: rgba(255,255,255,.1) !important; }}
div[data-baseweb="input"]:focus-within > div, div[data-baseweb="textarea"]:focus-within > div {{ border-color: rgba(91,140,255,.7) !important; box-shadow: 0 0 0 3px rgba(91,140,255,.18) !important; }}
div[data-testid="stDataFrame"] {{ border-radius: 14px; overflow: hidden; border:1px solid rgba(255,255,255,.08); }}
div[data-testid="stAlert"] {{ border-radius: 14px; }}
div[data-testid="stTabs"] button[role="tab"] {{ font-weight:600; color: var(--muted); }}
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{ color:#fff; }}
div[data-testid="stTabs"] div[data-baseweb="tab-highlight"] {{ background: linear-gradient(90deg, var(--blue), var(--violet)); }}
div[data-testid="stExpander"] {{ border-radius: 14px; border:1px solid rgba(255,255,255,.08); background: rgba(255,255,255,.02); }}
hr {{ border-color: rgba(255,255,255,.07) !important; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 18px !important; border: 1px solid rgba(255,255,255,.08) !important;
  background: linear-gradient(165deg, rgba(24,33,68,.92), rgba(14,21,46,.94)); box-shadow: 0 14px 40px rgba(0,0,0,.26);
  padding: 4px 6px; transition: border-color .2s ease; }}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {{ border-color: rgba(91,140,255,.28) !important; }}
.feed-row {{ display:flex; gap:12px; padding:11px 0; border-bottom:1px solid rgba(255,255,255,.06); }}
.feed-row:last-child {{ border-bottom:none; }}
.bar-row {{ margin: 12px 0; }}
.bar-head {{ display:flex; justify-content:space-between; font-size:.88rem; margin-bottom:6px; }}
.bar-head span:last-child {{ color: var(--muted); font-variant-numeric: tabular-nums; }}
.prob-row {{ display:flex; align-items:center; gap:10px; margin: 6px 0; font-size:.85rem; }}
.prob-row .name {{ width: 150px; color: var(--muted); }}
.prob-row .track {{ flex:1; }}
.prob-row .pct {{ width: 44px; text-align:right; font-variant-numeric: tabular-nums; }}
.nav-foot {{ font-size:.75rem; color: var(--muted); line-height:1.6; margin-top: 1rem; }}

@media (max-width: 768px) {{
  .block-container {{ padding: 1rem 16px 2rem; }}
  .page-title {{ font-size: 1.55rem; }}
  .kpi-value {{ font-size: 1.6rem; }}
  .stepper {{ grid-template-columns: 1fr; }}
}}
"""

_ICON_SHIELD = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3z"/>'
    '<path d="M9 12l2 2 4-4"/></svg>'
)


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def brand_block() -> None:
    st.markdown(
        f'<div class="brand"><div class="brand-mark">{_ICON_SHIELD}</div>'
        '<div><div class="brand-name">CampusPulse AI</div>'
        '<div class="brand-sub">Campus operations</div></div></div>',
        unsafe_allow_html=True,
    )


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        '<div class="page-header">'
        f'<span class="eyebrow"><span class="dot"></span>{esc(eyebrow)}</span>'
        f'<div class="page-title">{esc(title)}</div>'
        f'<p class="page-sub">{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def kpi_grid(items: list[dict]) -> None:
    """items: dicts with label, value, hint, accent (hex)."""
    cards = "".join(
        f'<div class="kpi" style="--accent:{esc(i.get("accent", C["blue"]))}">'
        f'<div class="kpi-label">{esc(i["label"])}</div>'
        f'<div class="kpi-value">{esc(i["value"])}</div>'
        f'<div class="kpi-hint">{esc(i.get("hint", ""))}</div></div>'
        for i in items
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


def badge(text: str, color: str) -> str:
    return (
        f'<span class="badge" style="color:{esc(color)};border-color:{esc(color)}55;'
        f'background:{esc(color)}1F"><span class="bdot"></span>{esc(text)}</span>'
    )


def status_badge(status: str) -> str:
    return badge(status, C_STATUS.get(status, C["muted"]))


def priority_badge(priority: str) -> str:
    return badge(priority, config.PRIORITY_COLORS.get(priority, C["muted"]))


def demo_badge() -> str:
    return '<span class="badge demo">Demo data</span>'


C_STATUS = config.STATUS_COLORS


def empty_state(title: str, body: str, icon: str = "+") -> None:
    st.markdown(
        '<div class="empty"><div class="e-icon">'
        f'<span style="font-size:1.3rem;font-weight:700">{esc(icon)}</span></div>'
        f'<h4>{esc(title)}</h4><p>{esc(body)}</p></div>',
        unsafe_allow_html=True,
    )


@contextmanager
def card(title: str = "", subtitle: str = "") -> Iterator[None]:
    """A bordered card that can wrap any Streamlit element (charts, forms, tables)."""
    box = st.container(border=True)
    with box:
        if title:
            st.markdown(f'<div class="card-title">{esc(title)}</div>', unsafe_allow_html=True)
        if subtitle:
            st.markdown(f'<div class="card-sub">{esc(subtitle)}</div>', unsafe_allow_html=True)
        yield


def stepper(status: str) -> str:
    order = list(config.STATUSES)
    idx = order.index(status) if status in order else 0
    labels = ["Submitted", "In Progress", "Resolved"]
    out = []
    for i, label in enumerate(labels):
        cls = "step"
        if i < idx or (status == "Resolved" and i == 2):
            cls += " done"
        if i == idx and status != "Resolved":
            cls += " current"
        if i == 2 and status == "Resolved":
            cls += " current"
        out.append(f'<div class="{cls}">{esc(label)}</div>')
    return f'<div class="stepper">{"".join(out)}</div>'


def timeline_html(events: list[dict]) -> str:
    if not events:
        return '<p class="muted">No activity yet.</p>'
    items = "".join(
        '<div class="feed-item"><div class="feed-dot"></div><div>'
        f'<div class="feed-text">{esc(e["message"])}</div>'
        f'<div class="feed-meta">{esc(e["created_at"])}</div></div></div>'
        for e in events
    )
    return f'<div>{items}</div>'


def reasons_html(reasons: list[str]) -> str:
    rows = []
    for r in reasons:
        text = esc(r)
        if text.startswith("[Rule-based]"):
            text = text.replace("[Rule-based]", '<span class="tag-rule">Rule-based</span>', 1)
        elif text.startswith("[ML]"):
            text = text.replace("[ML]", '<span class="tag-ml">ML</span>', 1)
        rows.append(f'<div class="reason">{text}</div>')
    return "".join(rows)


def progress_rows(items: list[tuple[str, float, str]]) -> str:
    """items: (label, percent 0-100, right-hand text)."""
    rows = []
    for label, pct, right in items:
        pct = max(0.0, min(100.0, float(pct)))
        rows.append(
            '<div class="bar-row"><div class="bar-head">'
            f'<span>{esc(label)}</span><span>{esc(right)}</span></div>'
            f'<div class="track"><span style="width:{pct:.1f}%"></span></div></div>'
        )
    return "".join(rows)


def probability_rows(probs: dict[str, float], top: int = 3) -> str:
    ranked = sorted(probs.items(), key=lambda kv: kv[1], reverse=True)[:top]
    rows = []
    for name, p in ranked:
        rows.append(
            f'<div class="prob-row"><span class="name">{esc(name)}</span>'
            f'<div class="track"><span style="width:{p * 100:.1f}%"></span></div>'
            f'<span class="pct">{p * 100:.0f}%</span></div>'
        )
    return "".join(rows)


def feed_html(events: list[dict]) -> str:
    if not events:
        return '<p class="muted">No activity yet. Submitted and updated complaints appear here.</p>'
    rows = []
    for e in events:
        rows.append(
            '<div class="feed-row"><div class="feed-dot"></div><div>'
            f'<div class="feed-text"><span class="ref">{esc(e.get("reference", ""))}</span> '
            f'{esc(e["message"])}</div>'
            f'<div class="feed-meta">{esc(e.get("title", ""))} · {esc(e["created_at"])}</div></div></div>'
        )
    return "".join(rows)
