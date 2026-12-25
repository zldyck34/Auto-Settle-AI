"""The "scanning car" animation shown while something slow is running."""
from contextlib import contextmanager
from html import escape

import streamlit as st

CAR_OUTLINE_SVG = (
    '<svg viewBox="0 0 280 85">'
    '<path d="M 18,58 L 32,58 A 17,17 0 0,1 66,58 L 184,58 A 17,17 0 0,1 218,58 L 255,58 C 264,58 270,52 270,45 C 270,39 265,35 252,33 L 220,31 L 185,14 C 178,11 168,10 150,10 L 105,10 C 92,10 80,14 68,23 L 40,33 L 20,37 C 14,38 10,43 10,49 C 10,54 14,58 18,58 Z" '
    'fill="rgba(128,128,128,0.08)" stroke="rgba(128,128,128,0.4)" stroke-width="2" stroke-linejoin="round"/>'
    '<path d="M 75,24 L 108,14 L 142,14 L 142,31 L 65,31 Z M 148,14 L 182,14 L 212,31 L 148,31 Z" '
    'fill="none" stroke="rgba(128,128,128,0.3)" stroke-width="1.5"/>'
    '<circle cx="49" cy="58" r="15" fill="rgba(0,0,0,0.3)" stroke="rgba(128,128,128,0.4)" stroke-width="2.5"/>'
    '<circle cx="49" cy="58" r="5" fill="rgba(128,128,128,0.3)"/>'
    '<circle cx="201" cy="58" r="15" fill="rgba(0,0,0,0.3)" stroke="rgba(128,128,128,0.4)" stroke-width="2.5"/>'
    '<circle cx="201" cy="58" r="5" fill="rgba(128,128,128,0.3)"/>'
    '<path d="M 262,41 L 268,45" stroke="rgba(239,68,68,0.45)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M 12,44 L 18,47" stroke="rgba(245,158,11,0.45)" stroke-width="2.5" stroke-linecap="round"/>'
    '</svg>'
)

CAR_FILLED_SVG = (
    '<svg viewBox="0 0 280 85">'
    '<defs>'
    '<linearGradient id="carBodyGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
    '<stop offset="0%" stop-color="#EB6F46"/>'
    '<stop offset="55%" stop-color="#FF8A50"/>'
    '<stop offset="100%" stop-color="#22A55A"/>'
    '</linearGradient>'
    '</defs>'
    '<path d="M 18,58 L 32,58 A 17,17 0 0,1 66,58 L 184,58 A 17,17 0 0,1 218,58 L 255,58 C 264,58 270,52 270,45 C 270,39 265,35 252,33 L 220,31 L 185,14 C 178,11 168,10 150,10 L 105,10 C 92,10 80,14 68,23 L 40,33 L 20,37 C 14,38 10,43 10,49 C 10,54 14,58 18,58 Z" '
    'fill="url(#carBodyGrad)" stroke="#EB6F46" stroke-width="2" stroke-linejoin="round"/>'
    '<path d="M 75,24 L 108,14 L 142,14 L 142,31 L 65,31 Z M 148,14 L 182,14 L 212,31 L 148,31 Z" '
    'fill="rgba(255,255,255,0.35)" stroke="#ffffff" stroke-width="1.5"/>'
    '<circle cx="49" cy="58" r="15" fill="#131A2A" stroke="#22A55A" stroke-width="2.5"/>'
    '<circle cx="49" cy="58" r="5" fill="#22A55A"/>'
    '<circle cx="201" cy="58" r="15" fill="#131A2A" stroke="#22A55A" stroke-width="2.5"/>'
    '<circle cx="201" cy="58" r="5" fill="#22A55A"/>'
    '<path d="M 262,41 L 268,45" stroke="#EF4444" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M 12,44 L 18,47" stroke="#FFD166" stroke-width="3" stroke-linecap="round"/>'
    '</svg>'
)


@contextmanager
def car_loading(message):
    placeholder = st.empty()
    placeholder.markdown(
        '<div class="carload-card"><div class="car-scanner">'
        f'<div class="car-layer-outline">{CAR_OUTLINE_SVG}</div>'
        f'<div class="car-fill-reveal">{CAR_FILLED_SVG}</div></div>'
        f'<div class="scan-text"><span class="scan-dot"></span><span>{escape(message)}</span></div></div>',
        unsafe_allow_html=True)
    try:
        yield
    finally:
        placeholder.empty()
