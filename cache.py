"""Streamlit-cached wrappers for expensive, rarely changing computations."""
import streamlit as st

from campuspulse import ml


@st.cache_resource(show_spinner=False)
def classifier_ready() -> bool:
    """Train the ML model once per server process."""
    return ml.get_model() is not None


@st.cache_resource(show_spinner=False)
def model_report() -> dict:
    return ml.evaluate()
