"""The offer step: the marked photo, the cash offer, and the other choices."""
import time

import streamlit as st

import claims_db
import core
from core import inr
from language import reply_text, tr
from screens import claim_cards as cards
from screens import claim_details, payment


def show(claim, settings):
    photo, offer = st.columns([1.3, 1], gap="large")
    with photo:
        cards.show_damage(claim)
    with offer:
        with st.container(key="offer"):
            _show_cash_offer(claim)
        with st.expander(tr("Ask for more", "ज़्यादा राशि माँगें"), expanded=len(st.session_state.chat) > 1):
            _show_chat(claim, settings)
        with st.expander(tr("Repair at a garage instead", "इसके बजाय गैराज में मरम्मत")):
            _show_garage_option(claim)
    claim_details.show(claim, settings.rails)
    if settings.is_admin:
        with st.expander("Insurer details"):
            cards.show_insurer_details(claim, settings.rails)


def _show_cash_offer(claim):
    if claim.get("approved"):
        st.markdown(f'<p class="note good">{tr("A person checked and approved your claim.", "एक व्यक्ति ने जाँच कर आपका दावा स्वीकृत किया।")}</p>', unsafe_allow_html=True)
    st.markdown(cards.offer_dial(tr("Cash offer", "नकद प्रस्ताव"), claim["offer"], claim), unsafe_allow_html=True)
    upi_id = payment.upi_input()
    if st.button(tr(f"Accept {inr(claim['offer'])}", f"{inr(claim['offer'])} स्वीकार करें"), type="primary", key="accept", width="stretch") and payment.check_upi(upi_id):
        claim["status"] = "settled"
        claim["amount"] = claim["offer"]
        claims_db.log("DECISION", f"SETTLED at {inr(claim['offer'])} (Instant Cash Settlement)")
        payment.pay(claim, upi_id)
        st.rerun()
    payment.show_demo_note()
    if not claim.get("approved"):
        st.caption(tr("Passed the photo, policy and repeat-claim checks.", "फोटो, पॉलिसी और दोहरे दावे की जाँच में सही पाया गया।"))


def _show_garage_option(claim):
    st.markdown(tr(f"Your claim is worth **{inr(claim['net'])}** towards a garage repair, which is more than the cash offer. A person checks the car first, so it takes longer.",
                   f"गैराज में मरम्मत के लिए आपके दावे का मूल्य **{inr(claim['net'])}** है, जो नकद प्रस्ताव से अधिक है। पहले कोई व्यक्ति कार की जाँच करेगा, इसलिए समय ज़्यादा लगेगा।"))
    if st.button(tr("Ask for an inspection", "जाँच का अनुरोध करें"), key="garage", width="stretch"):
        claim["status"] = "escalated"
        claim["flags"].append("Customer requested in-person surveyor inspection over cash settlement")
        claims_db.update_claim(st.session_state.cid, state="Needs review", detail="ESCALATED: In-person surveyor requested")
        claims_db.log("DECISION", "ESCALATED: Customer requested in-person surveyor inspection")
        st.rerun()


# Chat. Messages are kept as (sender, text shown); replies are stored in English and translated when shown.


def _show_chat(claim, settings):
    for sender, message in st.session_state.chat:
        with st.chat_message(sender):
            st.write(reply_text(message) if sender == "assistant" else message)

    with st.container(horizontal=True, key="quick_replies"):
        for key, label, message in _quick_replies(claim):
            if st.button(label, key=key):
                _send(claim, message, label, settings)

    with st.form("chat_counter_form", clear_on_submit=True, border=False):
        message = st.text_input(tr("Or name your amount", "या अपनी राशि लिखें"), placeholder="₹5,200").strip()
        if st.form_submit_button(tr("Send", "भेजें")) and message:
            _send(claim, message, message, settings)


def _quick_replies(claim):
    """(key, button label, message core.py understands) for replies that stay inside the approved range."""
    offer, highest = claim["offer"], claim["hi"]
    middle = round((offer + highest) / 2 / 10) * 10
    top = int(highest // 10 * 10)
    replies = []
    if middle > offer + 1:
        replies.append(("qr_mid", tr(f"Ask for {inr(middle)}", f"{inr(middle)} माँगें"), f"Can you do ₹{middle}?"))
    if top > offer + 1 and top != middle:
        replies.append(("qr_top", tr(f"Ask for {inr(top)}", f"{inr(top)} माँगें"), f"Can you do ₹{top}?"))
    replies.append(("qr_human", tr("Talk to a person", "किसी व्यक्ति से बात करें"), "I would like to talk to a person"))
    return replies


def _send(claim, message, shown, settings):
    """Show the customer's message and a typing indicator, then add the rule-based reply."""
    st.session_state.chat.append(("user", shown))
    claims_db.log("CUSTOMER", message)
    with st.chat_message("assistant"):
        st.markdown('<div class="typing"><i></i><i></i><i></i></div>', unsafe_allow_html=True)
        reply = core.negotiate(claim, message, settings.rails)
        time.sleep(0.7)  # so the reply feels conversational
    st.session_state.chat.append(("assistant", reply))

    if claim["status"] == "settled":
        claims_db.log("DECISION", f"SETTLED at {inr(claim['amount'])}")
    elif claim["status"] == "escalated":
        claims_db.update_claim(st.session_state.cid, state="Needs review", detail="ESCALATED: " + claim["flags"][-1])
        claims_db.log("DECISION", "ESCALATED: " + claim["flags"][-1])
    else:
        claims_db.log("OFFER", f"round {claim['round']} offer {inr(claim['offer'])}")
    st.rerun()
