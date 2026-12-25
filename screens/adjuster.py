"""The insurer's pages: claims desk and audit trail."""
import json
import os
from html import escape

import streamlit as st

import claims_db
from core import inr
from language import tr
from sample_cases import SAMPLE_CASES
from screens.claim_cards import claim_plate
from screens.photo_view import damage_photo, file_url

# state saved in claims_db: (English, Hindi, colour)
STATES = {
    "Needs review": ("Needs a decision", "निर्णय बाकी", "wait"),
    "Open": ("Offer made", "प्रस्ताव दिया", "open"),
    "Auto-settled": ("Paid automatically", "अपने-आप भुगतान", "good"),
    "Approved by adjuster": ("Approved by adjuster", "सर्वेयर द्वारा स्वीकृत", "good"),
    "Rejected by adjuster": ("Declined by adjuster", "सर्वेयर द्वारा अस्वीकृत", "stop"),
}


def show_dashboard():
    queue = claims_db.load()["queue"]
    waiting = [entry for entry in queue if entry.get("state") == "Needs review"]
    if waiting:
        st.markdown("### " + tr("Waiting for your decision", "आपके निर्णय की प्रतीक्षा में") + f" ({len(waiting)})")
        for i, entry in enumerate(waiting):
            with st.container(key=f"review_{i}"):
                _show_review(entry, i)
    else:
        st.markdown("### " + tr("Nothing is waiting for you", "कोई दावा प्रतीक्षा में नहीं है"))
        st.caption(tr("Claims the app can't settle safely will appear here.", "जो दावे ऐप सुरक्षित रूप से नहीं निपटा सकता, वे यहाँ दिखेंगे।"))
    if queue:
        _show_totals(queue)
        _show_all_claims(queue)
        _show_reset()


def _show_review(entry, i):
    """Photo on the left, reasons and the approve/decline buttons on the right."""
    claim_id = entry["id"]
    photo, decision = st.columns([1.2, 1], gap="large")
    with photo:
        _show_claim_photo(entry)
    with decision:
        st.markdown(claim_plate(claim_id), unsafe_allow_html=True)
        reasons = entry.get("detail", "Human review required").removeprefix("ESCALATED: ").split("; ")
        st.markdown(f'<h4>{tr("Why it needs you", "आपकी ज़रूरत क्यों है")}</h4><ul class="reasons">{"".join(f"<li>{escape(r)}</li>" for r in reasons)}</ul>'
                    f'<dl class="bill"><div class="sum"><dt>{tr("Claim value", "दावे का मूल्य")}</dt><dd>{inr(entry.get("net", 0))}</dd></div></dl>', unsafe_allow_html=True)
        approve, decline = st.columns(2)
        if approve.button(tr("Approve", "स्वीकृत करें"), key=f"app_{claim_id}_{i}", type="primary", width="stretch"):
            _decide(claim_id, "approved", status="negotiating", flags=[])
        if decline.button(tr("Decline", "अस्वीकार करें"), key=f"rej_{claim_id}_{i}", width="stretch"):
            _decide(claim_id, "rejected", status="rejected")


def _is_open_claim(claim_id):
    """True if this is the claim currently shown on this visitor's New claim page."""
    return bool(st.session_state.get("claim")) and st.session_state.get("cid") == claim_id


def _decide(claim_id, decision, **claim_changes):
    claims_db.update_claim(claim_id, state=f"{decision.title()} by adjuster")
    claims_db.log("ADJUSTER", f"{claim_id} {decision}")
    if _is_open_claim(claim_id):
        st.session_state.claim.update(claim_changes)
    st.rerun()


def _show_claim_photo(entry):
    """Only this visitor's current photo and the bundled samples are available; uploads are not stored."""
    sample = SAMPLE_CASES.get(entry.get("sample_key"))
    if "img" in st.session_state and _is_open_claim(entry["id"]):
        photo, whole_photo_box = st.session_state.img
        st.markdown(damage_photo(photo, st.session_state.claim["items"], whole_photo_box), unsafe_allow_html=True)
    elif sample and os.path.exists(sample["path"]):
        st.markdown(f'<div class="photo"><img src="{file_url(sample["path"])}" alt="{escape(sample["title"])}"></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="no-photo">{tr("No photo to show. Uploaded photos are not kept.", "दिखाने के लिए फोटो नहीं है। अपलोड की गई फोटो रखी नहीं जाती।")}</div>', unsafe_allow_html=True)


# All claims


def _count(queue, state):
    return sum(1 for entry in queue if entry.get("state") == state)


def _show_totals(queue):
    st.markdown("### " + tr("All claims", "सभी दावे"))
    instant = _count(queue, "Auto-settled")
    facts = [
        (tr("Claims", "दावे"), len(queue)),
        (tr("Paid without a person", "बिना व्यक्ति के भुगतान"), f"{instant / len(queue):.0%}"),
        (tr("Total paid", "कुल भुगतान"), inr(sum(entry.get("paid", 0) for entry in queue))),
        (tr("Saved against repair estimates", "मरम्मत अनुमान से बचत"), inr(sum(entry.get("saved", 0) for entry in queue))),
    ]
    cells = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in facts)
    bar = ""
    for state, (english, hindi, colour) in STATES.items():
        count = _count(queue, state)
        if count:
            bar += f'<div class="{colour}" style="flex:{count}"><b>{count}</b> {tr(english, hindi)}</div>'
    st.markdown(f'<dl class="facts">{cells}</dl><div class="split">{bar}</div>', unsafe_allow_html=True)


def _show_all_claims(queue):
    names = {None: tr("All claims", "सभी दावे"), **{state: tr(english, hindi) for state, (english, hindi, _) in STATES.items()}}
    chosen = st.selectbox(tr("Show", "दिखाएं"), list(names), format_func=names.get, key="q_filter_choice")
    claims = [entry for entry in reversed(queue) if chosen is None or entry.get("state") == chosen]
    if not claims:
        st.caption(tr("No claims in this group yet.", "इस समूह में अभी कोई दावा नहीं है।"))
        return
    st.markdown(f'<div class="claims">{"".join(_claim_row(entry) for entry in claims)}</div>', unsafe_allow_html=True)


def _claim_row(entry):
    state = entry.get("state", "")
    english, hindi, colour = STATES.get(state, (state, state, "open"))
    paid = entry.get("paid", 0)
    money = tr(f"Paid {inr(paid)}", f"भुगतान {inr(paid)}") if paid else tr(f"Worth {inr(entry.get('net', 0))}", f"मूल्य {inr(entry.get('net', 0))}")
    return f'<div>{claim_plate(entry["id"])}<span class="state {colour}">{escape(tr(english, hindi))}</span><b>{money}</b></div>'


def _show_reset():
    with st.popover(tr("Clear demo data", "डेमो डेटा साफ़ करें")):
        st.write(tr("This deletes every claim and the audit trail for all visitors. It can't be undone.", "इससे सभी दावे और ऑडिट ट्रेल सबके लिए मिट जाएंगे। इसे वापस नहीं लाया जा सकता।"))
        if st.button(tr("Delete everything", "सब मिटाएं"), key="reset", type="primary"):
            claims_db.save(claims_db.empty())
            st.rerun()


def show_audit_trail():
    entries = claims_db.load()["log"]
    if not entries:
        st.caption(tr("Every step of a claim is recorded here. Nothing yet.", "दावे का हर कदम यहाँ दर्ज होता है। अभी कुछ नहीं है।"))
        return
    st.dataframe(entries[::-1], width="stretch", column_config={"t": tr("Time", "समय"), "ev": tr("Event", "घटना"), "detail": tr("Detail", "विवरण")})
    st.download_button(tr("Download audit trail", "ऑडिट ट्रेल डाउनलोड करें"), json.dumps(entries, indent=1), "audit_trail.json")
