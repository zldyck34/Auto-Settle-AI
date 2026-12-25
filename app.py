"""Auto-Settle AI: instant offers for minor car damage. Start with: streamlit run app.py"""
from pathlib import Path

import streamlit as st

from language import tr
from screens import adjuster, admin_login, compare_models, how_it_works, new_claim, top_bar
from screens.loading import opening_html
from settings import customer_settings, load_model_profiles

ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title="Auto-Settle AI", page_icon=str(ASSETS / "icon.png"), layout="wide", initial_sidebar_state="collapsed")
css = (ASSETS / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>\n{css}</style>{opening_html()}", unsafe_allow_html=True)
load_model_profiles()


def customer_pages():
    new_claim.show(customer_settings())
    with st.expander(tr("How it works", "यह कैसे काम करता है")):
        how_it_works.show()


def insurer_pages():
    desk, claim, audit, compare, rules, about = st.tabs([
        tr("Claims desk", "दावा डेस्क"),
        tr("New claim", "नया दावा"),
        tr("Audit trail", "ऑडिट ट्रेल"),
        tr("Compare models", "मॉडल तुलना"),
        tr("Rules and AI models", "नियम और एआई मॉडल"),
        tr("How it works", "यह कैसे काम करता है"),
    ])
    with rules:  # first, because the other tabs use these settings
        settings = admin_login.show_admin_settings()
    with claim:
        new_claim.show(settings)
    with desk:
        adjuster.show_dashboard()
    with audit:
        adjuster.show_audit_trail()
    with compare:
        compare_models.show()
    with about:
        how_it_works.show()


top_bar.show()
if st.session_state.get("admin_on"):
    admin_login.require_login()
    insurer_pages()
else:
    customer_pages()
