"""The bar at the top: name, language switch and insurer login."""
import streamlit as st

from language import is_hindi, switch_language, tr
from screens import my_claims
from screens.logo import LOGO


def show():
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.markdown(f'<div class="brand">{LOGO}<b>Auto-Settle AI</b><span class="demo">{tr("Demo, no real money", "डेमो, असली पैसा नहीं")}</span></div>', unsafe_allow_html=True)
        with st.container(key="topbar_actions", horizontal=True, horizontal_alignment="right", gap="small"):
            if not st.session_state.get("admin_on"):
                my_claims.show_menu()
            st.button("English" if is_hindi() else "हिंदी", key="language", on_click=switch_language)
            if st.session_state.get("admin_on"):
                label = tr("Log out", "लॉग आउट") if st.session_state.get("is_admin") else tr("Back", "वापस")
                st.button(label, key="insurer", on_click=_leave_insurer_view)
            else:
                st.button(tr("Insurer login", "बीमाकर्ता"), key="insurer", on_click=_open_insurer_view)


def _open_insurer_view():
    st.session_state.admin_on = True


def _leave_insurer_view():
    """Also logs out, so the next person at this screen has to enter the password."""
    st.session_state.admin_on = False
    st.session_state.is_admin = False
