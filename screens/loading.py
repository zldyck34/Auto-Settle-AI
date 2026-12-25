"""The car that fills with colour while the AI looks at a photo."""
from contextlib import contextmanager
from html import escape

import streamlit as st

_BODY = "M 18,58 L 32,58 A 17,17 0 0,1 66,58 L 184,58 A 17,17 0 0,1 218,58 L 255,58 C 264,58 270,52 270,45 C 270,39 265,35 252,33 L 220,31 L 185,14 C 178,11 168,10 150,10 L 105,10 C 92,10 80,14 68,23 L 40,33 L 20,37 C 14,38 10,43 10,49 C 10,54 14,58 18,58 Z"
_WINDOWS = "M 75,24 L 108,14 L 142,14 L 142,31 L 65,31 Z M 148,14 L 182,14 L 212,31 L 148,31 Z"
_CAR = (f'<svg viewBox="0 0 280 85" aria-hidden="true"><path class="body" d="{_BODY}"/><path class="window" d="{_WINDOWS}"/>'
        '<circle class="wheel" cx="49" cy="58" r="14"/><circle class="wheel" cx="201" cy="58" r="14"/></svg>')


@contextmanager
def car_loading(message):
    placeholder = st.empty()
    placeholder.markdown(f'<div class="scan" role="status"><div class="scan-car">{_CAR}<div class="scan-fill">{_CAR}</div></div><p>{escape(message)}</p></div>',
                         unsafe_allow_html=True)
    try:
        yield
    finally:
        placeholder.empty()
