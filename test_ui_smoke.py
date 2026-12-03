"""Runs every page of the Streamlit app headlessly. Skipped when Streamlit is absent."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "app.py"


def test_app_starts_without_exceptions():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
