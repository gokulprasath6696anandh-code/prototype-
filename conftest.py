"""Shared fixtures. Every test gets its own empty SQLite file, so the real
campuspulse.db is never read or modified by the test suite."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv("CAMPUSPULSE_DB", str(tmp_path / "test_campuspulse.db"))
    from campuspulse import db
    db.init_db()
    yield tmp_path / "test_campuspulse.db"
