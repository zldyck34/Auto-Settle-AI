"""The bar at the top: AI model, language and admin switch, followed by the page header."""
import streamlit as st

from language import LANGUAGES, tr


def show_top_bar():
    """Draw the bar. Returns (name of the chosen model, True if admin mode is switched on)."""
    with st.container(border=True):
        brand, engine, language, admin = st.columns([2.8, 3.0, 1.6, 1.4], vertical_alignment="center")
        brand.markdown('<div class="top-nav-anchor"></div><div class="nav-brand-wrap"><span class="nav-brand">🚗 Auto-Settle AI</span><span class="nav-badge-pill">● STP ACTIVE</span></div>', unsafe_allow_html=True)
        model = _choose_model(engine)
        language.radio("Language", LANGUAGES, horizontal=True, label_visibility="collapsed", key="app_lang")
        admin_on = admin.toggle(tr("Admin mode", "एडमिन"), key="admin_on")
    return model, admin_on


def _choose_model(column):
    profiles = st.session_state.profiles
    configured = [name for name, profile in profiles.items() if profile is not None]
    if not configured:
        return next(iter(profiles))
    if len(configured) == 1:
        column.markdown(f'<span style="font-size:0.85rem;color:#888">⚡ Engine: <b>{configured[0]}</b></span>', unsafe_allow_html=True)
        return configured[0]
    if st.session_state.get("active_model_choice") not in configured:
        st.session_state.active_model_choice = configured[0]
    return column.radio("AI Engine", configured, horizontal=True, label_visibility="collapsed", key="active_model_choice")


def show_header():
    title = tr("⚡ Instant Touchless FNOL Claims Engine", "⚡ त्वरित टचलेस मोटर बीमा दावा इंजन")
    intro = tr("Snap or upload a photo of your vehicle damage. An AI model reads the damage, fixed pricing rules calculate the claim, and you get an instant cash offer, or a human adjuster takes over if anything is uncertain.",
               "अपने वाहन की क्षति की फोटो अपलोड करें। एआई मॉडल क्षति की जांच करता है, निश्चित नियमों से दावे की गणना होती है, और आपको तुरंत नकद भुगतान मिलता है।")
    st.markdown(f'<div class="hero"><span class="tag">{title}</span><h1>Auto-Settle AI</h1><p>{intro}</p></div>', unsafe_allow_html=True)
    _show_progress_steps()


def _show_progress_steps():
    claim = st.session_state.get("claim")
    if not claim:
        current = 0
    elif claim["status"] == "negotiating":
        current = 2
    else:
        current = 3

    steps = [tr("① Upload", "① फोटो अपलोड"), tr("② Assessment", "② क्षति विश्लेषण"),
             tr("③ Offer", "③ त्वरित प्रस्ताव"), tr("④ Decision", "④ निपटान")]
    cells = ""
    for i, name in enumerate(steps):
        state = "done" if i < current else "on" if i == current else ""
        cells += f'<div class="step {state}">{name}</div>'
    st.markdown(f'<div class="steps">{cells}</div>', unsafe_allow_html=True)
