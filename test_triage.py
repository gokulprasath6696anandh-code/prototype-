import pytest

from campuspulse import config, triage
from campuspulse.triage import analyze, classify_rules
from campuspulse.textutil import normalise


def test_wifi_report_with_lab_words_is_network_not_classroom():
    a = analyze("Wi-Fi is not working in the computer science laboratory",
                "The wifi in the CS lab has been down since morning.")
    assert a.category == "Network / Wi-Fi"
    assert a.department == "IT Support"


@pytest.mark.parametrize("title, desc, category", [
    ("Water tap leaking", "The tap in the washroom is leaking all day.", "Water / Plumbing"),
    ("Projector not working", "The classroom projector does not turn on.", "Classroom / Equipment"),
    ("Garbage not collected", "Dustbin near the canteen is overflowing with garbage.", "Cleanliness"),
    ("Power cut in library", "No electricity in the reading room since morning.", "Electrical"),
    ("Security guard missing", "There is no security guard at the main gate at night.", "Safety / Security"),
])
def test_clear_reports_are_categorised(title, desc, category):
    assert analyze(title, desc).category == category


@pytest.mark.parametrize("text, level", [
    ("sparking wires near the socket", "Critical"),
    ("the wifi is not working", "High"),
    ("the fan is slow sometimes", "Low"),
    ("the lamp needs a new bulb", "Medium"),
])
def test_priority_levels(text, level):
    assert classify_rules(normalise(text)).priority == level


def test_unknown_text_falls_back_to_general_for_review():
    a = analyze("Lorem ipsum", "dolor sit amet consectetur")
    assert a.category == config.GENERAL
    assert a.department == "Campus Administration"
    assert a.needs_review is True


def test_empty_input_does_not_crash():
    a = analyze("", "")
    assert a.category == config.GENERAL


def test_every_decision_carries_explanations():
    a = analyze("Pipe burst", "Water is flooding the walkway near the canteen.")
    assert a.reasons
    assert all(r.startswith("[Rule-based]") or r.startswith("[ML]") for r in a.reasons)


def test_ambiguous_keywords_are_flagged():
    rule = classify_rules(normalise("projector wifi"))
    assert rule.ambiguous is True
    assert set(rule.leaders) == {"Network / Wi-Fi", "Classroom / Equipment"}


def test_works_without_ml_model(monkeypatch):
    monkeypatch.setattr(triage.ml, "get_model", lambda: None)
    a = analyze("Water tap leaking", "The tap in the washroom is leaking all day.")
    assert a.category == "Water / Plumbing"
    assert a.ml_available is False
    assert any("ML" in r for r in a.reasons)


def test_department_always_matches_category():
    for title, desc in [("wifi down", "no internet in lab"), ("lock broken", "door lock broken at hostel")]:
        a = analyze(title, desc)
        assert a.department == config.DEPARTMENT_BY_CATEGORY[a.category]


def test_readme_demo_example_is_reproducible():
    """The walkthrough in README.md relies on this exact result."""
    a = analyze("Wi-Fi is not working in the computer science laboratory",
                "The wifi in the CS lab has been down since morning.")
    assert (a.category, a.priority, a.department) == ("Network / Wi-Fi", "High", "IT Support")
