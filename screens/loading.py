"""Loading screens: a short opening when the app starts, and a cover over the first panel while the AI works."""
from contextlib import contextmanager
from html import escape

import streamlit as st

from language import tr
from screens.logo import LOGO


def opening_html():
    """Shown once per visit while the page is drawn behind it; the style sheet fades it out by itself."""
    if "opened" in st.session_state:
        return ""
    st.session_state.opened = True
    return f'<div class="opening" aria-hidden="true">{LOGO}<b>Auto-Settle AI</b></div>'


@contextmanager
def checking_photo(cover, title, text, photo_url):
    """Fill the placeholder `cover` until the work inside the `with` block is done."""
    late = tr("This is taking longer than usual. We are still working on it.", "इसमें सामान्य से ज़्यादा समय लग रहा है। काम अभी जारी है।")
    cover.markdown(f'<div class="checking" role="status"><div><div class="scan-photo"><img src="{photo_url}" alt=""><i></i></div><div>{LOGO}<h2>{escape(title)}</h2><p>{escape(text)}</p><p class="late">{late}</p></div></div></div>', unsafe_allow_html=True)
    try:
        yield
    finally:
        cover.empty()
