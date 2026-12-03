"""Dashboard calculations. Pure functions over the complaints DataFrame."""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from . import config

_EMPTY = pd.DataFrame(columns=["created_at", "status", "priority", "category"])


def _frame(df: pd.DataFrame | None) -> pd.DataFrame:
    if df is None or df.empty:
        return _EMPTY.copy()
    return df


def summarize(df: pd.DataFrame | None) -> dict:
    df = _frame(df)
    total = len(df)
    pending = int((df.status == "Pending").sum())
    in_progress = int((df.status == "In Progress").sum())
    resolved = int((df.status == "Resolved").sum())
    open_critical = int(((df.priority == "Critical") & (df.status != "Resolved")).sum())
    resolution_pct = round(resolved / total * 100, 1) if total else 0.0
    return {
        "total": total,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "open_critical": open_critical,
        "resolution_pct": resolution_pct,
    }


def category_counts(df: pd.DataFrame | None) -> pd.DataFrame:
    """Every known category, including zeros, sorted by count (largest first)."""
    df = _frame(df)
    counts = df["category"].value_counts() if not df.empty else pd.Series(dtype=int)
    out = pd.DataFrame({"category": list(config.ALL_CATEGORIES)})
    out["count"] = out["category"].map(counts).fillna(0).astype(int)
    return out.sort_values("count", ascending=False, kind="stable").reset_index(drop=True)


def priority_counts(df: pd.DataFrame | None) -> pd.DataFrame:
    df = _frame(df)
    counts = df["priority"].value_counts() if not df.empty else pd.Series(dtype=int)
    out = pd.DataFrame({"priority": list(config.PRIORITIES)})
    out["count"] = out["priority"].map(counts).fillna(0).astype(int)
    return out


def status_counts(df: pd.DataFrame | None) -> pd.DataFrame:
    df = _frame(df)
    counts = df["status"].value_counts() if not df.empty else pd.Series(dtype=int)
    out = pd.DataFrame({"status": list(config.STATUSES)})
    out["count"] = out["status"].map(counts).fillna(0).astype(int)
    return out


def weekly_trend(df: pd.DataFrame | None, weeks: int = 8, today: datetime | None = None) -> pd.DataFrame:
    """Submissions per week for the last ``weeks`` weeks (weeks start on Monday)."""
    today = pd.Timestamp(today or datetime.now()).normalize()
    this_monday = today - pd.Timedelta(days=today.weekday())
    starts = [this_monday - pd.Timedelta(weeks=w) for w in range(weeks - 1, -1, -1)]
    df = _frame(df)
    created = pd.to_datetime(df["created_at"], errors="coerce") if not df.empty else pd.Series(dtype="datetime64[ns]")
    week_start = created.dt.normalize() - pd.to_timedelta(created.dt.weekday, unit="D")
    counts = week_start.value_counts() if not df.empty else pd.Series(dtype=int)
    return pd.DataFrame({
        "week": [s.strftime("%d %b") for s in starts],
        "submitted": [int(counts.get(s, 0)) for s in starts],
    })


def resolution_by_category(df: pd.DataFrame | None) -> pd.DataFrame:
    df = _frame(df)
    rows = []
    for cat in config.ALL_CATEGORIES:
        sub = df[df.category == cat] if not df.empty else df
        total = len(sub)
        resolved = int((sub.status == "Resolved").sum()) if total else 0
        rows.append({
            "category": cat,
            "total": total,
            "resolved": resolved,
            "pct": round(resolved / total * 100, 1) if total else 0.0,
        })
    return pd.DataFrame(rows)
