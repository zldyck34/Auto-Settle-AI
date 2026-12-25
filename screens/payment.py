"""The last step: UPI details for a claim agreed in the chat, then the receipt. No real money moves."""
import hashlib
import re
import time

import streamlit as st

import claims_db
from core import inr
from language import tr
from screens import claim_cards as cards
from screens import claim_details

DEMO_UPI_ID = "rahul.demo@okhdfcbank"
UPI_ID_FORMAT = r"[A-Za-z0-9._-]{2,}@[A-Za-z]{2,}"


def show(claim, settings):
    _, middle, _ = st.columns([1, 1.6, 1])
    with middle:
        if st.session_state.get("receipt"):
            _show_receipt(st.session_state.receipt)
        else:
            _show_payout_form(claim)
    with st.expander(tr("Claim details", "दावे का विवरण")):
        claim_details.show(claim, settings.rails)
        if settings.is_admin:
            cards.show_insurer_details(claim, settings.rails)


def upi_input():
    return st.text_input(tr("Your UPI ID", "आपकी UPI ID"), value=DEMO_UPI_ID, key="upi_id").strip()


def check_upi(upi_id):
    if re.fullmatch(UPI_ID_FORMAT, upi_id):
        return True
    st.error(tr("Check the UPI ID. It should look like name@bank.", "UPI ID जाँचें। यह name@bank जैसी होनी चाहिए।"))
    return False


def demo_note():
    """Only shown on phones, where the top bar has no room for its "Demo" label."""
    st.markdown(f'<p class="small phone-only">{tr("Demo, no real money", "डेमो, असली पैसा नहीं")}</p>', unsafe_allow_html=True)


def _show_payout_form(claim):
    """For a claim agreed in the chat."""
    with st.container(key="offer"):
        st.markdown(cards.offer_dial(tr("Agreed amount", "तय राशि"), claim["amount"], claim), unsafe_allow_html=True)
        upi_id = upi_input()
        if st.button(tr(f"Get {inr(claim['amount'])}", f"{inr(claim['amount'])} पाएं"), type="primary", key="pay", width="stretch") and check_upi(upi_id):
            pay(claim, upi_id)
            st.rerun()
        demo_note()


def pay(claim, upi_id):
    """Simulated: no money moves."""
    amount = claim["amount"]
    saved = claim["gross"] - amount
    seconds = time.time() - claim["started"]
    hidden_upi_id = "**" + upi_id[2:]
    claims_db.update_claim(st.session_state.cid, state="Paid after approval" if claim.get("approved") else "Auto-settled", detail="SETTLED", paid=amount, saved=saved, seconds=seconds)
    claims_db.log("PAYOUT", f"Simulated UPI transfer of {inr(amount)} to {hidden_upi_id}")
    st.session_state.receipt = {
        "id": "TXN" + hashlib.sha1(f"{st.session_state.cid}{time.time()}".encode()).hexdigest()[:10].upper(),
        "claim": st.session_state.code,
        "ts": time.strftime("%d %b %Y, %H:%M:%S"),
        "to": hidden_upi_id,
        "amt": amount,
        "garage": claim["gross"],
        "seconds": seconds,
    }


def _show_receipt(receipt):
    st.markdown(cards.receipt_card(receipt), unsafe_allow_html=True)
    st.download_button(tr("Download receipt", "रसीद डाउनलोड करें"), cards.receipt_text(receipt), f"AutoSettle_Receipt_{receipt['claim']}.txt", "text/plain", width="stretch")
    start_over_button()


def start_over_button(kind="primary"):
    if st.button(tr("Start another claim", "नया दावा शुरू करें"), key="start_over", type=kind, width="stretch"):
        for key in ("claim", "receipt", "img", "code"):
            st.session_state.pop(key, None)
        st.rerun()
