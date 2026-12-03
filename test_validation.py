import pytest

from campuspulse.validation import ValidationError, clean_block, clean_line, validate_submission

GOOD = dict(
    title="Wi-Fi not working",
    description="The wifi in the library has been down since morning.",
    location="Central Library",
    reporter="Priya Nair",
)


def test_clean_line_strips_control_characters_and_newlines():
    assert clean_line("  hello\x00\n  world\t ") == "hello world"


def test_clean_block_keeps_paragraphs_but_limits_blank_lines():
    assert clean_block("a\r\n\r\n\r\n\r\nb") == "a\n\nb"


def test_valid_submission_is_returned_cleaned():
    out = validate_submission(
        "  Wi-Fi   not working ", GOOD["description"], " Central Library ", "  Priya  Nair "
    )
    assert out["title"] == "Wi-Fi not working"
    assert out["location"] == "Central Library"
    assert out["reporter"] == "Priya Nair"


def test_all_problems_are_reported_together():
    with pytest.raises(ValidationError) as exc:
        validate_submission("ab", "short", "", "")
    assert set(exc.value.errors) == {"title", "description", "location", "reporter"}


def test_description_needs_minimum_length():
    with pytest.raises(ValidationError) as exc:
        validate_submission(GOOD["title"], "wifi broken", GOOD["location"], GOOD["reporter"])
    assert "description" in exc.value.errors


def test_description_needs_three_words_even_when_long():
    long_two_words = "a" * 20 + " " + "b" * 20
    with pytest.raises(ValidationError) as exc:
        validate_submission(GOOD["title"], long_two_words, GOOD["location"], GOOD["reporter"])
    assert "description" in exc.value.errors


def test_overlong_title_is_rejected():
    with pytest.raises(ValidationError):
        validate_submission("x" * 200, GOOD["description"], GOOD["location"], GOOD["reporter"])
