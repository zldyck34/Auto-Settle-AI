"""Admin login and the insurer's settings panel."""
import hmac
import os

import streamlit as st

from settings import Settings, admin_password, model_type


def require_login():
    """Stop the page here unless the visitor may use admin mode."""
    if st.session_state.get("is_admin"):
        return
    password = admin_password()
    if password:
        _show_login_form(password)
        st.stop()
    if os.getenv("ALLOW_OPEN_ADMIN") != "1":  # local demos only
        with _center_card("🔒 Admin is locked", "No admin password is configured."):
            st.info("Set ADMIN_PASSWORD in the app's Secrets to enable the insurer console (or ALLOW_OPEN_ADMIN=1 for a local demo).")
        st.stop()


def _show_login_form(password):
    with _center_card("🔒 Insurer login", "Enter the admin password to open the adjuster console."):
        with st.form("admin_login", clear_on_submit=True):
            entered = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", type="primary", width="stretch")
        if not submitted:
            return
        if hmac.compare_digest(entered.encode(), password.encode()):
            st.session_state.is_admin = True
            st.rerun()
        st.error("Incorrect password.")


def _center_card(title, caption):
    _, middle, _ = st.columns([1, 1.2, 1])
    with middle:
        st.markdown("<div style='height:10vh'></div>", unsafe_allow_html=True)
        card = st.container(border=True)
        with card:
            st.markdown(f"### {title}")
            st.caption(caption)
    return card


def _log_out():
    st.session_state.is_admin = False
    st.session_state.admin_on = False


def show_admin_settings():
    """Let the insurer change the rules; returns the Settings to use for claims."""
    with st.expander("⚙️ Admin settings: guardrails, policy record, AI models"):
        rails_column, policy_column, models_column = st.columns(3)
        with rails_column:
            rails = _edit_rails()
        with policy_column:
            policy = _edit_policy()
        with models_column:
            model = _edit_models()
        st.button("Log out", on_click=_log_out)
    return Settings(model=model, rails=rails, policy=policy, is_admin=True)


def _edit_rails():
    st.markdown("**Guardrails**")
    return {
        "lo": st.number_input("Offer floor (% of net claim)", 1, 100, 75) / 100,
        "hi": st.number_input("Offer ceiling (%)", 1, 100, 90) / 100,
        "step": st.number_input("Concession per round (%)", 1, 50, 4) / 100,
        "max_rounds": st.number_input("Max negotiation rounds", 1, 10, 3),
        "min_conf": st.number_input("Min AI confidence (%)", 0, 100, 70),
        "cap": st.number_input("Auto-settle cap (₹)", 0, 1000000, 25000),
    }


def _edit_policy():
    st.markdown("**Policy record**")
    return {
        "active": st.selectbox("Status", ["Active", "Lapsed"]) == "Active",
        "limit": st.number_input("Max claim limit (₹)", 0, 1000000, 50000),
        "excess": st.number_input("Policy excess (₹)", 0, 100000, 1000),
        "age": st.number_input("Vehicle age (years)", 0, 30, 3),
        "claims": st.number_input("Claims in last 12 months", 0, 20, 0),
    }


def _edit_models():
    st.markdown("**AI models**")
    name = st.text_input("Name", key="pn")
    kind = st.selectbox("Type", ["openai-compatible", "anthropic", "ollama"], key="pt")
    model = st.text_input("Model name (must support images)", key="pm")
    base_url = st.text_input("Base URL (not for anthropic)", key="pb")
    key = st.text_input("API key (this session only)", type="password", key="pk")
    if st.button("Add model") and name and model:
        st.session_state.profiles[name] = {"type": model_type(kind), "model": model, "base_url": base_url, "key": key}
    chosen = st.selectbox("Model used for claims", list(st.session_state.profiles))
    return st.session_state.profiles[chosen]
