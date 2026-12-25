"""Auto-Settle AI: instant offers for minor car damage. Start with: streamlit run app.py"""
import time
from pathlib import Path

import streamlit as st

from language import tr
from screens import adjuster, admin_login, assumptions, compare_models, new_claim, top_bar
from screens.loading import car_loading
from settings import DEFAULT_POLICY, DEFAULT_RAILS, Settings, load_model_profiles

CUSTOMER_TABS = {
    "New claim": "नया दावा (Claim)",
    "Assumptions": "मान्यताएं व नियम (Rules)",
}
ADMIN_TABS = {
    "New claim": "नया दावा (Claim)",
    "Adjuster dashboard": "सर्वेयर डैशबोर्ड (Adjuster)",
    "Audit trail": "ऑडिट ट्रेल (Audit)",
    "Assumptions": "मान्यताएं व नियम (Rules)",
    "Compare models": "मॉडल तुलना (Compare)",
}

st.set_page_config(page_title="Auto-Settle AI", page_icon="⚡", layout="wide", initial_sidebar_state="collapsed")
css = (Path(__file__).parent / "assets" / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>\n{css}</style>", unsafe_allow_html=True)
load_model_profiles()

if "splash_done" not in st.session_state:  # once per visit
    with car_loading("Starting Auto-Settle AI..."):
        time.sleep(1.6)
    st.session_state.splash_done = True

model_name, admin_on = top_bar.show_top_bar()
if admin_on:
    admin_login.require_login()
    settings = admin_login.show_admin_settings()
else:
    settings = Settings(st.session_state.profiles[model_name], DEFAULT_RAILS, DEFAULT_POLICY)
top_bar.show_header()

names = ADMIN_TABS if settings.is_admin else CUSTOMER_TABS
tabs = dict(zip(names, st.tabs([tr(english, hindi) for english, hindi in names.items()])))
with tabs["New claim"]:
    new_claim.show(settings)
with tabs["Assumptions"]:
    assumptions.show()
if settings.is_admin:
    with tabs["Adjuster dashboard"]:
        adjuster.show_dashboard()
    with tabs["Audit trail"]:
        adjuster.show_audit_trail()
    with tabs["Compare models"]:
        compare_models.show()
