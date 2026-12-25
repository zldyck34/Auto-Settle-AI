"""Lets customers come back to a claim: a list of this visitor's claims, and a lookup by claim number."""
import json

import streamlit as st
from PIL import Image

import claims_db
import core
from language import tr
from sample_cases import SAMPLE_CASES

# state saved in claims_db: what it means for the customer
STATUS = {
    "Needs review": ("waiting for a person to check it", "जाँच की प्रतीक्षा में"),
    "Open": ("offer ready", "प्रस्ताव तैयार"),
    "Approved by adjuster": ("approved, offer ready", "स्वीकृत, प्रस्ताव तैयार"),
    "Rejected by adjuster": ("declined", "अस्वीकृत"),
    "Auto-settled": ("paid", "भुगतान हुआ"),
    "Paid after approval": ("paid", "भुगतान हुआ"),
}


def show_menu():
    """The "My claims" button in the top bar."""
    entries = [entry for entry in map(claims_db.find_by_code, reversed(_photos())) if entry]
    label = tr("My claims", "मेरे दावे") + (f" ({len(entries)})" if entries else "")
    with st.container(key="my_claims_menu"), st.popover(label):
        for entry in entries:
            text = f"{entry['code']}: {tr(*STATUS.get(entry['state'], (entry['state'],) * 2))}"
            if st.button(text, key="open_" + entry["code"], width="stretch"):
                _open(entry)
        with st.form("track", border=False):
            code = st.text_input(tr("Find a claim by its number", "दावा संख्या से खोजें"), placeholder="C1-AB2D", key="track_code")
            if st.form_submit_button(tr("Show claim", "दावा दिखाएं"), key="track", width="stretch"):
                entry = claims_db.find_by_code(code)
                if entry:
                    _open(entry)
                st.error(tr("We can't find that claim number. It looks like C1-AB2D.", "यह दावा संख्या नहीं मिली। यह C1-AB2D जैसी होती है।"))


def _photos():
    """{claim number: photo or None} for the claims made or opened during this visit."""
    return st.session_state.setdefault("my_claims", {})


def remember(code):
    _photos()[code] = st.session_state.get("img")


def _open(entry):
    photo = _photos().get(entry["code"]) or _sample_photo(entry)
    if photo:
        st.session_state.img = photo
    else:
        st.session_state.pop("img", None)  # uploaded photos are not stored
    st.session_state.claim = entry["claim"]
    st.session_state.receipt = entry.get("receipt")
    st.session_state.cid, st.session_state.code = entry["id"], entry["code"]
    st.session_state.chat = []
    remember(entry["code"])
    st.rerun()


def _sample_photo(entry):
    case = SAMPLE_CASES.get(entry.get("sample_key"))
    return (Image.open(case["path"]).convert("RGB"), case["finding"].get("box")) if case else None


def sync():
    """Bring in the adjuster's decision or a payment made elsewhere, then save this visitor's own changes."""
    claim = st.session_state.get("claim")
    entry = claims_db.find_by_code(st.session_state.get("code", "")) if claim else None
    if not entry:
        return
    if entry.get("receipt") and not st.session_state.get("receipt"):
        st.session_state.claim, st.session_state.receipt = entry["claim"], entry["receipt"]
        return
    if claim["status"] == "escalated" and entry["state"] == "Approved by adjuster":
        claim.update(status="negotiating", flags=[], approved=True)
    elif claim["status"] == "escalated" and entry["state"] == "Rejected by adjuster":
        claim["status"] = "rejected"
    if claim["status"] == "negotiating" and not st.session_state.chat:
        st.session_state.chat.append(("assistant", core.opening(claim)))

    current = json.loads(json.dumps({"claim": claim, "receipt": st.session_state.get("receipt")}))
    if any(entry.get(key) != value for key, value in current.items()):
        claims_db.update_claim(entry["id"], **current)
