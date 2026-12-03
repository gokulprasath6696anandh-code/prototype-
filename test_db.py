import sqlite3

import pytest

from campuspulse import db
from campuspulse.validation import ValidationError

FIELDS = dict(
    title="Wi-Fi not working",
    description="The wifi in the library has been down since morning.",
    location="Central Library",
    reporter="Priya Nair",
    category="Network / Wi-Fi",
    priority="High",
    department="IT Support",
)


def _submit(**overrides):
    return db.submit_issue(**{**FIELDS, **overrides})


def test_init_is_idempotent():
    db.init_db()
    db.init_db()
    assert db.total_count() == 0


def test_submit_creates_unique_references():
    refs = set()
    for i in range(5):
        row = _submit(reporter=f"Student {i}")
        refs.add(row["reference"])
        assert row["status"] == "Pending"
    assert len(refs) == 5
    assert all(r.startswith("CP-") for r in refs)


def test_same_reporter_same_report_is_blocked():
    _submit()
    with pytest.raises(db.DuplicateSubmissionError):
        _submit()
    assert db.total_count() == 1


def test_different_reporter_may_report_same_problem():
    _submit()
    _submit(reporter="Rohan Gupta")
    assert db.total_count() == 2


def test_invalid_submission_stores_nothing():
    with pytest.raises(ValidationError):
        _submit(title="x")
    assert db.total_count() == 0


def test_status_update_is_logged_and_idempotent():
    row = _submit()
    assert db.update_status(row["id"], "In Progress") is True
    assert db.update_status(row["id"], "In Progress") is False
    assert db.get_issue(row["id"])["status"] == "In Progress"
    kinds = [a["message"] for a in db.activity_for(row["id"])]
    assert "Administrator changed status from Pending to In Progress" in kinds


def test_status_update_rejects_bad_input():
    row = _submit()
    with pytest.raises(ValueError):
        db.update_status(row["id"], "Closed")
    with pytest.raises(db.NotFoundError):
        db.update_status(99999, "Resolved")


def test_department_assignment():
    row = _submit()
    assert db.assign_department(row["id"], "Plumbing Team") is True
    assert db.get_issue(row["id"])["department"] == "Plumbing Team"
    with pytest.raises(ValueError):
        db.assign_department(row["id"], "Pizza Team")


def test_filters_and_search():
    _submit(category="Network / Wi-Fi", priority="High")
    _submit(reporter="Rohan Gupta", title="Garbage near canteen",
            description="Dustbin is overflowing with garbage.", location="Cafeteria",
            category="Cleanliness", priority="Medium", department="Housekeeping")
    assert len(db.list_issues(category="Cleanliness")) == 1
    assert len(db.list_issues(priority="High")) == 1
    assert len(db.list_issues(query="garbage")) == 1
    assert len(db.list_issues(query="cafeteria")) == 1


def test_search_treats_wildcards_literally():
    _submit()
    assert len(db.list_issues(query="%")) == 0
    assert len(db.list_issues(query="_")) == 0


def test_sql_injection_attempt_is_harmless():
    _submit()
    evil = "'; DROP TABLE issues; --"
    assert len(db.list_issues(query=evil)) == 0
    assert db.total_count() == 1


def test_reference_lookup_is_case_insensitive():
    row = _submit()
    assert db.get_by_reference(row["reference"].lower())["id"] == row["id"]
    assert db.get_by_reference("CP-99999") is None


def test_migration_keeps_records_from_original_prototype(isolated_db):
    isolated_db.unlink()  # start from a brand-new file, as the old prototype left it
    raw = sqlite3.connect(isolated_db)
    raw.execute("""CREATE TABLE issues (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        description TEXT NOT NULL, location TEXT NOT NULL, reporter TEXT NOT NULL,
        category TEXT NOT NULL, priority TEXT NOT NULL, department TEXT NOT NULL,
        status TEXT NOT NULL, created_at TEXT NOT NULL)""")
    raw.execute("INSERT INTO issues (title, description, location, reporter, category, priority, "
                "department, status, created_at) VALUES ('Old', 'Old record here', 'Block A', "
                "'Student', 'Electrical', 'Low', 'Electrical Maintenance', 'Pending', '2025-01-01 10:00')")
    raw.commit()
    raw.close()

    db.init_db()
    rows = db.list_issues()
    assert len(rows) == 1
    assert rows.iloc[0]["title"] == "Old"
    assert rows.iloc[0]["reference"] == "CP-00001"
    assert db.demo_count() == 0


def test_reset_demo_never_deletes_real_reports():
    real = _submit()
    db.insert_demo_issue(title="Demo one", description="Illustrative demo complaint", location="Cafeteria",
                         reporter="Demo", category="Cleanliness", priority="Low",
                         department="Housekeeping", status="Pending")
    removed = db.delete_demo_data()
    assert removed == 1
    assert db.get_issue(real["id"]) is not None
    assert db.demo_count() == 0
