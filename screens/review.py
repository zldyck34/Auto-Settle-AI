"""Shown when a claim goes to a person, or an adjuster has declined it."""
import streamlit as st

from language import reason_text, tr
from screens import claim_cards as cards
from screens import claim_details
from screens.payment import start_over_button


def show(claim, settings):
    photo, message = st.columns([1.3, 1], gap="large")
    with photo:
        cards.show_damage(claim, show_prices=False)
    with message:
        if claim["status"] == "rejected":
            _show_message("stop", tr("Your claim was declined", "आपका दावा अस्वीकार हुआ"),
                          tr("A person reviewed this claim and decided that no payment is due.", "एक व्यक्ति ने इस दावे की जाँच की और तय किया कि भुगतान देय नहीं है।"))
        else:
            _show_message("wait", tr("A person will check this claim", "इस दावे की जाँच कोई व्यक्ति करेगा"),
                          tr("No offer has been made yet. Here is why:", "अभी कोई प्रस्ताव नहीं दिया गया है। कारण:"),
                          list(dict.fromkeys(reason_text(flag) for flag in claim["flags"])))
            st.markdown(f'<p class="keep">{tr("Keep your claim number to come back later:", "बाद में लौटने के लिए अपनी दावा संख्या रखें:")} <b>{st.session_state.code}</b></p>', unsafe_allow_html=True)
            if st.button(tr("Check for a decision", "निर्णय देखें"), key="refresh", width="stretch"):  # a decision would have replaced this page
                st.caption(tr("No decision yet. Please check again later.", "अभी कोई निर्णय नहीं हुआ है। कृपया बाद में फिर देखें।"))
        start_over_button()
    claim_details.show(claim, settings.rails, has_offer=False)
    if settings.is_admin:
        with st.expander("Insurer details", expanded=True):
            cards.show_insurer_details(claim, settings.rails)


def _show_message(level, title, text, reasons=()):
    cards_html = "".join(f"<li>{cards.escape(reason)}</li>" for reason in reasons)
    st.markdown(f'<div class="notice {level}"><h2>{title}</h2><p>{text}</p>{f"<ul>{cards_html}</ul>" if reasons else ""}</div>', unsafe_allow_html=True)
