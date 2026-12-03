"""SQLite persistence layer.

Every query is parameterised, every write runs inside a transaction, and the
schema migrates forward in place so an existing ``campuspulse.db`` from the
original prototype keeps all of its records.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from typing import Any, Iterator

import pandas as pd

from . import config
from .textutil import normalise
from .validation import validate_submission

DUPLICATE_WINDOW_HOURS = 24
NEAR_DUPLICATE_RATIO = 0.92


class DuplicateSubmissionError(Exception):
    """The same reporter has already submitted this complaint recently."""


class NotFoundError(LookupError):
    """No complaint exists with the requested id."""


# Original prototype schema. Kept verbatim so old databases still open.
_BASE_TABLE = """
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    location TEXT NOT NULL,
    reporter TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    department TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
)"""

_ACTIVITY_TABLE = """
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
)"""

# Columns added after the original release. Names come from this constant
# mapping only, never from user input.
_EXTRA_COLUMNS = {
    "reference": "TEXT",
    "updated_at": "TEXT",
    "is_demo": "INTEGER NOT NULL DEFAULT 0",
    "ai_source": "TEXT",
    "ai_reasons": "TEXT",
    "ai_confidence": "REAL",
}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def make_reference(issue_id: int) -> str:
    return f"CP-{issue_id:05d}"


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(config.get_db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create or upgrade the schema. Safe to call on every app start."""
    with transaction() as conn:
        conn.execute(_BASE_TABLE)
        conn.execute(_ACTIVITY_TABLE)
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(issues)")}
        for name, ddl in _EXTRA_COLUMNS.items():
            if name not in cols:
                conn.execute(f"ALTER TABLE issues ADD COLUMN {name} {ddl}")
        conn.execute(
            "UPDATE issues SET reference = 'CP-' || printf('%05d', id) WHERE reference IS NULL"
        )
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_issues_reference ON issues(reference)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_issues_status ON issues(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_activity_issue ON activity(issue_id)")


def _row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    data = dict(row)
    raw = data.get("ai_reasons")
    try:
        data["ai_reasons"] = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        data["ai_reasons"] = []
    data["is_demo"] = bool(data.get("is_demo"))
    return data


def _require(value: str, allowed: tuple[str, ...], field: str) -> str:
    if value not in allowed:
        raise ValueError(f"Invalid {field}: {value!r}")
    return value


def _log(conn: sqlite3.Connection, issue_id: int, kind: str, message: str, at: str | None = None) -> None:
    conn.execute(
        "INSERT INTO activity (issue_id, kind, message, created_at) VALUES (?, ?, ?, ?)",
        (issue_id, kind, message, at or _now()),
    )


def _insert(
    conn: sqlite3.Connection,
    *,
    title: str,
    description: str,
    location: str,
    reporter: str,
    category: str,
    priority: str,
    department: str,
    status: str = "Pending",
    created_at: str | None = None,
    is_demo: bool = False,
    ai_source: str | None = None,
    ai_reasons: list[str] | None = None,
    ai_confidence: float | None = None,
) -> int:
    _require(category, config.ALL_CATEGORIES, "category")
    _require(priority, config.PRIORITIES, "priority")
    _require(department, config.DEPARTMENTS, "department")
    _require(status, config.STATUSES, "status")
    stamp = created_at or _now()
    cur = conn.execute(
        """INSERT INTO issues
           (title, description, location, reporter, category, priority, department,
            status, created_at, updated_at, is_demo, ai_source, ai_reasons, ai_confidence)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            title, description, location, reporter, category, priority, department,
            status, stamp, stamp, int(is_demo), ai_source,
            json.dumps(ai_reasons or []), ai_confidence,
        ),
    )
    issue_id = int(cur.lastrowid)
    conn.execute("UPDATE issues SET reference = ? WHERE id = ?", (make_reference(issue_id), issue_id))
    _log(conn, issue_id, "submitted", f"Reported by {reporter}", stamp)
    if status != "Pending":
        # Historical rows (demo seed) get a plausible status-change entry.
        later = (datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S") + timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        _log(conn, issue_id, "status", f"Status set to {status}", min(later, _now()))
    return issue_id


def _find_duplicate(conn: sqlite3.Connection, reporter: str, description: str, location: str) -> dict | None:
    """Return a recent submission by the same reporter that is effectively identical."""
    cutoff = (datetime.now() - timedelta(hours=DUPLICATE_WINDOW_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    rows = conn.execute(
        """SELECT id, reference, description, location FROM issues
           WHERE LOWER(reporter) = LOWER(?) AND created_at >= ?""",
        (reporter, cutoff),
    ).fetchall()
    target = normalise(description)
    for row in rows:
        if normalise(row["location"]) != normalise(location):
            continue
        same = normalise(row["description"]) == target
        similar = SequenceMatcher(None, normalise(row["description"]), target).ratio()
        if same or similar >= NEAR_DUPLICATE_RATIO:
            return dict(row)
    return None


def submit_issue(
    *,
    title: str,
    description: str,
    location: str,
    reporter: str,
    category: str,
    priority: str,
    department: str,
    ai_source: str | None = None,
    ai_reasons: list[str] | None = None,
    ai_confidence: float | None = None,
) -> dict[str, Any]:
    """Validate, de-duplicate and store a student complaint.

    Raises ``ValidationError`` for bad input and ``DuplicateSubmissionError``
    when the same reporter already filed the same report in the last 24 hours.
    """
    clean = validate_submission(title, description, location, reporter)
    with transaction() as conn:
        dup = _find_duplicate(conn, clean["reporter"], clean["description"], clean["location"])
        if dup:
            raise DuplicateSubmissionError(
                f"This looks like a report you already submitted ({dup['reference']}). "
                "Check 'My Complaints' to track it instead of filing it twice."
            )
        issue_id = _insert(
            conn,
            **clean,
            category=category,
            priority=priority,
            department=department,
            ai_source=ai_source,
            ai_reasons=ai_reasons,
            ai_confidence=ai_confidence,
        )
        row = _row(conn.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone())
    return row


def insert_demo_issue(**fields: Any) -> int:
    """Used by the demo seeder only. Marks the row so it can be reset safely."""
    with transaction() as conn:
        return _insert(conn, is_demo=True, **fields)


def list_issues(
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    department: str | None = None,
    query: str | None = None,
) -> pd.DataFrame:
    """Filtered complaints as a DataFrame, newest first. Filters are optional."""
    clauses, params = [], []
    if status:
        clauses.append("status = ?"); params.append(status)
    if priority:
        clauses.append("priority = ?"); params.append(priority)
    if category:
        clauses.append("category = ?"); params.append(category)
    if department:
        clauses.append("department = ?"); params.append(department)
    if query and query.strip():
        escaped = query.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        clauses.append(
            "(LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(description) LIKE ? ESCAPE '\\' "
            "OR LOWER(location) LIKE ? ESCAPE '\\' OR LOWER(reference) LIKE ? ESCAPE '\\' "
            "OR LOWER(reporter) LIKE ? ESCAPE '\\')"
        )
        params.extend([pattern] * 5)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM issues {where} ORDER BY created_at DESC, id DESC"
    with transaction() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_issue(issue_id: int) -> dict[str, Any] | None:
    with transaction() as conn:
        return _row(conn.execute("SELECT * FROM issues WHERE id = ?", (int(issue_id),)).fetchone())


def get_by_reference(reference: str) -> dict[str, Any] | None:
    with transaction() as conn:
        return _row(
            conn.execute("SELECT * FROM issues WHERE reference = ?", (reference.strip().upper(),)).fetchone()
        )


def issues_for_reporter(name: str) -> list[dict[str, Any]]:
    with transaction() as conn:
        rows = conn.execute(
            "SELECT * FROM issues WHERE LOWER(reporter) = LOWER(?) ORDER BY created_at DESC, id DESC",
            (name.strip(),),
        ).fetchall()
    return [_row(r) for r in rows]


def activity_for(issue_id: int) -> list[dict[str, Any]]:
    with transaction() as conn:
        rows = conn.execute(
            "SELECT kind, message, created_at FROM activity WHERE issue_id = ? ORDER BY created_at, id",
            (int(issue_id),),
        ).fetchall()
    return [dict(r) for r in rows]


def recent_activity(limit: int = 12) -> list[dict[str, Any]]:
    with transaction() as conn:
        rows = conn.execute(
            """SELECT a.kind, a.message, a.created_at, i.reference, i.title
               FROM activity a JOIN issues i ON i.id = a.issue_id
               ORDER BY a.created_at DESC, a.id DESC LIMIT ?""",
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]


def update_status(issue_id: int, new_status: str, actor: str = "Administrator") -> bool:
    """Change a complaint's status. Returns False when nothing actually changed."""
    _require(new_status, config.STATUSES, "status")
    with transaction() as conn:
        row = conn.execute("SELECT status FROM issues WHERE id = ?", (int(issue_id),)).fetchone()
        if row is None:
            raise NotFoundError(f"Complaint {issue_id} does not exist.")
        old = row["status"]
        if old == new_status:
            return False
        conn.execute(
            "UPDATE issues SET status = ?, updated_at = ? WHERE id = ?",
            (new_status, _now(), int(issue_id)),
        )
        _log(conn, int(issue_id), "status", f"{actor} changed status from {old} to {new_status}")
    return True


def assign_department(issue_id: int, department: str, actor: str = "Administrator") -> bool:
    _require(department, config.DEPARTMENTS, "department")
    with transaction() as conn:
        row = conn.execute("SELECT department FROM issues WHERE id = ?", (int(issue_id),)).fetchone()
        if row is None:
            raise NotFoundError(f"Complaint {issue_id} does not exist.")
        old = row["department"]
        if old == department:
            return False
        conn.execute(
            "UPDATE issues SET department = ?, updated_at = ? WHERE id = ?",
            (department, _now(), int(issue_id)),
        )
        _log(conn, int(issue_id), "assignment", f"{actor} assigned {department} (was {old})")
    return True


def open_issues_for_similarity(limit: int = 500) -> list[dict[str, Any]]:
    with transaction() as conn:
        rows = conn.execute(
            """SELECT id, reference, title, description, location, status
               FROM issues ORDER BY created_at DESC, id DESC LIMIT ?""",
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]


def demo_count() -> int:
    with transaction() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM issues WHERE is_demo = 1").fetchone()[0])


def total_count() -> int:
    with transaction() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM issues").fetchone()[0])


def delete_demo_data() -> int:
    """Remove only rows flagged as demo data. Real reports are never touched."""
    with transaction() as conn:
        conn.execute(
            "DELETE FROM activity WHERE issue_id IN (SELECT id FROM issues WHERE is_demo = 1)"
        )
        cur = conn.execute("DELETE FROM issues WHERE is_demo = 1")
        return int(cur.rowcount)
