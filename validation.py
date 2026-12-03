"""Input validation and sanitising for complaint submissions."""
from __future__ import annotations

import re

from . import config

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"[ \t]+")


class ValidationError(ValueError):
    """Raised with a ``{field: message}`` mapping of everything that is wrong."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


def clean_line(value: object) -> str:
    """Single-line text: strip control characters and collapse whitespace."""
    text = _CONTROL_CHARS.sub("", str(value or ""))
    return _WHITESPACE.sub(" ", text.replace("\r", " ").replace("\n", " ")).strip()


def clean_block(value: object) -> str:
    """Multi-line text: strip control characters, keep paragraph breaks."""
    text = _CONTROL_CHARS.sub("", str(value or "")).replace("\r\n", "\n").replace("\r", "\n")
    lines = [_WHITESPACE.sub(" ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def validate_submission(title, description, location, reporter) -> dict[str, str]:
    """Validate and normalise a complaint. Returns the cleaned fields.

    Raises ``ValidationError`` listing every invalid field at once so the UI
    can show all problems in a single pass.
    """
    clean = {
        "title": clean_line(title),
        "description": clean_block(description),
        "location": clean_line(location),
        "reporter": clean_line(reporter),
    }
    errors: dict[str, str] = {}

    if len(clean["title"]) < config.TITLE_MIN:
        errors["title"] = f"Title must be at least {config.TITLE_MIN} characters."
    elif len(clean["title"]) > config.TITLE_MAX:
        errors["title"] = f"Title must be at most {config.TITLE_MAX} characters."

    words = len(clean["description"].split())
    if len(clean["description"]) < config.DESC_MIN or words < 3:
        errors["description"] = (
            f"Please describe the problem in a bit more detail (at least {config.DESC_MIN} "
            "characters and 3 words)."
        )
    elif len(clean["description"]) > config.DESC_MAX:
        errors["description"] = f"Description must be at most {config.DESC_MAX} characters."

    if not clean["location"]:
        errors["location"] = "Please choose where the issue is."
    elif len(clean["location"]) > config.LOCATION_MAX:
        errors["location"] = f"Location must be at most {config.LOCATION_MAX} characters."

    if len(clean["reporter"]) < config.NAME_MIN:
        errors["reporter"] = "Please enter your name."
    elif len(clean["reporter"]) > config.NAME_MAX:
        errors["reporter"] = f"Name must be at most {config.NAME_MAX} characters."

    if errors:
        raise ValidationError(errors)
    return clean
