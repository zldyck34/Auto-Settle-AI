"""The insurer's pages: claims dashboard and audit trail."""
import json
import os

import streamlit as st

import claims_db
from core import inr
from language import tr
from photos import draw_damage_boxes
from sample_cases import SAMPLE_CASES, SEVERE_CRASH_PHOTO


def show_dashboard():
    queue = claims_db.load()["queue"]
    _show_totals(queue)
    _show_outcome_chart(queue)

    st.markdown("##### " + tr("Claims Queue & Adjuster Workbench", "दावा कतार एवं कार्यक्षेत्र"))
    claims = _filter_queue(queue)
    if not claims:
        st.info(tr("No claims match this filter.", "इस फ़िल्टर से कोई दावा मेल नहीं खाता।"))
    for i, entry in enumerate(claims):
        with st.container(border=True):
            if entry.get("state") == "Needs review":
                _show_review(entry, i)
            else:
                _show_row(entry)

    st.divider()
    if st.button(tr("Clear all stored data (demo reset)", "सभी डेटा साफ़ करें (डेमो रीसेट)")):
        claims_db.save(claims_db.empty())
        st.rerun()


def _count(queue, state):
    return sum(1 for entry in queue if entry.get("state") == state)


def _show_totals(queue):
    total = len(queue)
    instant = _count(queue, "Auto-settled")
    columns = st.columns(4)
    columns[0].metric(tr("Total Cases", "कुल दावे"), total)
    columns[1].metric(tr("Straight-Through Rate", "त्वरित निपटान दर (STP)"), f"{instant/total*100:.0f}%" if total else "-")
    columns[2].metric(tr("Avg Settlement Time", "औसत निपटान समय"), "42s", delta="vs 12d industry avg", delta_color="inverse")
    columns[3].metric(tr("Insurer Money Saved", "कुल बचत राशि"), inr(sum(entry.get("saved", 0) for entry in queue)))
    st.caption(tr("Industry benchmark: 10–14 day workshop turnaround vs 42s instant STP cash settlement. KPI metrics are simulated illustrative baselines.", "उद्योग मानक: 10-14 दिन की तुलना में 42 सेकंड में त्वरित निपटान।"))


def _show_outcome_chart(queue):
    import pandas as pd

    outcomes = {
        tr("Auto-settled (STP)", "स्वचालित स्वीकृत"): _count(queue, "Auto-settled"),
        tr("Needs review", "समीक्षाधीन"): _count(queue, "Needs review"),
        tr("Approved by adjuster", "सर्वेयर द्वारा स्वीकृत"): _count(queue, "Approved by adjuster"),
        tr("Rejected by adjuster", "अस्वीकृत"): _count(queue, "Rejected by adjuster"),
    }
    chart = pd.DataFrame({"Outcome": list(outcomes), "Claims": list(outcomes.values())}).set_index("Outcome")
    st.markdown("##### " + tr("Claims Distribution by Outcome", "परिणाम अनुसार दावों का वितरण"))
    st.bar_chart(chart, color="#EB6F46", height=200)


def _filter_queue(queue):
    states = {
        tr("All", "सभी"): None,
        tr("Needs review", "समीक्षाधीन"): "Needs review",
        tr("Auto-settled", "स्वचालित स्वीकृत"): "Auto-settled",
        tr("Approved by adjuster", "सर्वेयर द्वारा स्वीकृत"): "Approved by adjuster",
        tr("Rejected by adjuster", "अस्वीकृत"): "Rejected by adjuster",
    }
    chosen = st.radio(tr("Filter Queue", "कतार फ़िल्टर"), list(states), horizontal=True, label_visibility="collapsed", key="q_filter_choice")
    state = states.get(chosen)
    return [entry for entry in queue if state is None or entry.get("state") == state]


def _show_row(entry):
    claim_id, detail, status, paid = st.columns([1, 4, 2, 2], vertical_alignment="center")
    claim_id.write(f"**{entry['id']}**")
    detail.write(entry.get("detail", ""))
    state = entry.get("state", "")
    level = "ok" if "settled" in state.lower() or "approved" in state.lower() else "bad"
    status.markdown(f"<span class='pill {level}'>{state}</span>", unsafe_allow_html=True)
    paid.write(f"Paid: {inr(entry.get('paid', 0))}")


def _show_review(entry, i):
    """Photo on the left, reasons and the approve/reject buttons on the right."""
    claim_id = entry["id"]
    photo, decision = st.columns([1.1, 1.4], gap="medium")
    with photo:
        st.markdown(f"**{tr('AI Damage Inspection Photo', 'क्षति निरीक्षण फोटो')}**")
        _show_claim_photo(entry)
    with decision:
        st.markdown(f"### Claim {claim_id} &nbsp; <span class='pill warn'>{entry.get('state')}</span>", unsafe_allow_html=True)
        st.markdown(f"**{tr('Escalation Reasons / Safety Flags:', 'समीक्षा के कारण:')}**")
        st.error(entry.get("detail", "Human review required"))
        st.markdown(f"Net Claim Value: **{inr(entry.get('net', 0))}**")
        st.markdown(f"**{tr('Adjuster Decision:', 'सर्वेयर निर्णय:')}**")
        approve, reject = st.columns(2)
        if approve.button(f"✓ {tr('Approve Claim', 'दावा स्वीकृत करें')}", key=f"app_{claim_id}_{i}", type="primary", width="stretch"):
            _decide(claim_id, "approved", status="negotiating", flags=[])
        if reject.button(f"✕ {tr('Reject Claim', 'दावा अस्वीकृत करें')}", key=f"rej_{claim_id}_{i}", type="secondary", width="stretch"):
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
    claim_id = entry["id"]
    detail = str(entry.get("detail", "")).lower()
    sample = SAMPLE_CASES.get(entry.get("sample_key"))
    if "img" in st.session_state and st.session_state.get("cid") == claim_id:
        photo, whole_photo_box = st.session_state.img
        photo, _ = draw_damage_boxes(photo, st.session_state.get("claim", {}).get("items", []), whole_photo_box)
        st.image(photo, caption=f"Case {claim_id} Localized Bounding Boxes", width="stretch")
    elif sample and os.path.exists(sample["path"]):
        st.image(sample["path"], caption=f"Case {claim_id} Inspection Photo ({sample['title'].split(':')[0]})", width="stretch")
    elif os.path.exists(SEVERE_CRASH_PHOTO) and ("severe" in detail or "collision" in detail):
        st.image(SEVERE_CRASH_PHOTO, caption=f"Case {claim_id} Severe Collision Photo", width="stretch")
    else:
        st.info("Photo archived in secure claim vault.")


def show_audit_trail():
    entries = claims_db.load()["log"]
    st.dataframe(entries, width="stretch")
    st.download_button("Download audit trail (JSON)", json.dumps(entries, indent=1), "audit_trail.json")
