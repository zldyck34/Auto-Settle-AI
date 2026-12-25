"""English and Hindi text."""
import streamlit as st

LANGUAGES = ["English", "हिंदी"]


def is_hindi():
    return st.session_state.get("app_lang") == "हिंदी"


def tr(english, hindi):
    """Pick the text for the language chosen in the top bar."""
    return hindi if is_hindi() else english
