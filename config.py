"""Central configuration: constants shared by the backend and the UI."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def get_db_path() -> Path:
    """Database location. Read lazily so tests can point at a temp file.

    Defaults to ``campuspulse.db`` in the project root, which is where the
    original prototype kept its data, so existing records are preserved.
    """
    override = os.environ.get("CAMPUSPULSE_DB")
    return Path(override) if override else BASE_DIR / "campuspulse.db"


STATUSES = ("Pending", "In Progress", "Resolved")
PRIORITIES = ("Low", "Medium", "High", "Critical")
PRIORITY_RANK = {p: i for i, p in enumerate(PRIORITIES)}

CATEGORIES = (
    "Network / Wi-Fi",
    "Electrical",
    "Water / Plumbing",
    "Classroom / Equipment",
    "Cleanliness",
    "Safety / Security",
)
GENERAL = "General"
ALL_CATEGORIES = CATEGORIES + (GENERAL,)

DEPARTMENT_BY_CATEGORY = {
    "Network / Wi-Fi": "IT Support",
    "Electrical": "Electrical Maintenance",
    "Water / Plumbing": "Plumbing Team",
    "Classroom / Equipment": "Facilities Team",
    "Cleanliness": "Housekeeping",
    "Safety / Security": "Campus Security",
    GENERAL: "Campus Administration",
}
DEPARTMENTS = tuple(dict.fromkeys(DEPARTMENT_BY_CATEGORY.values()))

LOCATIONS = (
    "Academic Block A",
    "Academic Block B",
    "Academic Block C",
    "Central Library",
    "Computer & AI Labs",
    "Cafeteria",
    "Hostel Block",
    "Sports Complex",
    "Administration Building",
    "Parking & Main Gate",
    "Other",
)

# Input limits (enforced in validation.py and mirrored in the UI)
TITLE_MIN, TITLE_MAX = 5, 120
DESC_MIN, DESC_MAX = 15, 1500
NAME_MIN, NAME_MAX = 2, 60
LOCATION_MAX = 120
NOTES_MAX = 1000

# Design tokens (kept here so charts and CSS share one palette)
COLORS = {
    "bg": "#0A0F1F",
    "surface": "#101733",
    "surface_2": "#161E3E",
    "line": "rgba(255,255,255,0.08)",
    "text": "#E8ECF8",
    "muted": "#8C97B8",
    "blue": "#5B8CFF",
    "violet": "#8B5CF6",
    "green": "#34D399",
    "amber": "#FBBF24",
    "red": "#F43F5E",
}
STATUS_COLORS = {"Pending": "#FBBF24", "In Progress": "#8B5CF6", "Resolved": "#34D399"}
PRIORITY_COLORS = {"Low": "#64748B", "Medium": "#38BDF8", "High": "#FB923C", "Critical": "#F43F5E"}

# Prototype access gate for the admin console. NOT production authentication:
# it is a single shared passcode. Override it with the CAMPUSPULSE_ADMIN_PASSCODE
# environment variable before any real use.
ADMIN_PASSCODE_DEFAULT = "campus-admin"


def get_admin_passcode() -> str:
    return os.environ.get("CAMPUSPULSE_ADMIN_PASSCODE") or ADMIN_PASSCODE_DEFAULT
