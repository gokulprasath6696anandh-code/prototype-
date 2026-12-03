import pandas as pd

from campuspulse import config, db, ml, seed, stats


def test_seed_marks_rows_as_demo_and_populates_dashboard():
    assert seed.seed_if_empty() == len(seed.DEMO_REPORTS)
    assert db.demo_count() == len(seed.DEMO_REPORTS)
    assert db.total_count() == db.demo_count()


def test_seed_if_empty_does_nothing_when_data_exists():
    db.submit_issue(title="Real report", description="A real report from a student",
                    location="Cafeteria", reporter="Student A", category="Cleanliness",
                    priority="Low", department="Housekeeping")
    assert seed.seed_if_empty() == 0
    assert db.demo_count() == 0


def test_reset_demo_keeps_real_reports_and_reseeds():
    db.submit_issue(title="Real report", description="A real report from a student",
                    location="Cafeteria", reporter="Student A", category="Cleanliness",
                    priority="Low", department="Housekeeping")
    seed.seed_demo_data()
    deleted, inserted = seed.reset_demo()
    assert deleted == inserted == len(seed.DEMO_REPORTS)
    assert db.total_count() == inserted + 1
    assert len(db.list_issues(query="Real report")) == 1


def test_seeded_statuses_and_categories_are_valid():
    seed.seed_demo_data()
    df = db.list_issues()
    assert set(df.status) <= set(config.STATUSES)
    assert set(df.priority) <= set(config.PRIORITIES)
    assert set(df.category) <= set(config.ALL_CATEGORIES)


def test_summarize_matches_hand_counts():
    df = pd.DataFrame({
        "status": ["Pending", "In Progress", "Resolved", "Resolved"],
        "priority": ["Critical", "High", "Low", "Critical"],
        "category": ["Electrical", "Electrical", "Cleanliness", "Electrical"],
        "created_at": ["2026-11-30 10:00:00"] * 4,
    })
    s = stats.summarize(df)
    assert s["total"] == 4
    assert s["pending"] == 1
    assert s["in_progress"] == 1
    assert s["resolved"] == 2
    assert s["resolution_pct"] == 50.0
    assert s["open_critical"] == 1


def test_stats_are_safe_on_empty_data():
    s = stats.summarize(pd.DataFrame())
    assert s["total"] == 0 and s["resolution_pct"] == 0.0
    assert len(stats.category_counts(None)) == len(config.ALL_CATEGORIES)
    assert stats.weekly_trend(None)["submitted"].sum() == 0


def test_category_counts_include_zero_categories():
    df = pd.DataFrame({"category": ["Electrical"], "status": ["Pending"], "priority": ["Low"],
                       "created_at": ["2026-11-30 10:00:00"]})
    cc = stats.category_counts(df)
    assert cc.iloc[0]["category"] == "Electrical"
    assert cc["count"].sum() == 1
    assert len(cc) == len(config.ALL_CATEGORIES)


def test_weekly_trend_buckets_by_monday():
    df = pd.DataFrame({"created_at": ["2026-12-01 09:00:00", "2026-11-30 09:00:00", "2026-11-23 09:00:00"],
                       "status": ["Pending"] * 3, "priority": ["Low"] * 3, "category": ["Electrical"] * 3})
    trend = stats.weekly_trend(df, weeks=3, today=pd.Timestamp("2026-12-03"))
    # today is Thu 3 Dec 2026, so the current week starts Mon 30 Nov.
    assert list(trend["week"]) == ["16 Nov", "23 Nov", "30 Nov"]
    assert trend["submitted"].tolist() == [0, 1, 2]


def test_ml_model_trains_and_gives_probabilities():
    model = ml.get_model()
    assert model is not None
    assert set(model.classes) == set(config.CATEGORIES)
    pred = model.predict("the wifi in the lab keeps disconnecting")
    assert pred.category == "Network / Wi-Fi"
    assert abs(sum(pred.probabilities.values()) - 1.0) < 1e-6


def test_ml_evaluation_reports_honest_numbers():
    report = ml.evaluate()
    assert report["n_train"] == 96
    assert report["n_classes"] == 6
    assert 0.5 < report["cv_accuracy"] <= 1.0
