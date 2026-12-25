"""The result of a claim: summary, costs, and either an offer, a payment or an escalation."""
import hashlib
import re
import time
from html import escape

import streamlit as st

import claims_db
import core
import vision
from core import inr
from language import is_hindi, tr
from photos import draw_damage_boxes
from screens import claim_cards as cards

DEMO_UPI_ID = "rahul.demo@okhdfcbank"
UPI_ID_FORMAT = r"[A-Za-z0-9._-]{2,}@[A-Za-z]{2,}"


def show_claim(claim, settings):
    _show_banner(claim)
    with st.container(border=True):
        _show_summary(claim, settings)

    damage, costs = st.columns([1.05, 1], gap="large")
    with damage, st.container(border=True):
        _show_damage(claim, settings)
    with costs, st.container(border=True):
        st.markdown("#### Financial summary")
        st.markdown(cards.financial_summary(claim, settings.rails), unsafe_allow_html=True)
        st.caption(f"Parts {inr(claim['parts'])} + labour {inr(claim['labour'])}. Estimate band {inr(claim['band'][0])} to {inr(claim['band'][1])}.")

    with st.container(border=True):
        st.markdown("#### Where the estimate comes from")
        st.markdown(cards.part_table(claim), unsafe_allow_html=True)
        st.caption("Every figure is set by fixed pricing rules from a mock parts and labour table, not by the AI.")
    st.markdown(cards.savings_card(claim), unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(f"#### {tr('Quotation & Settlement Decision', 'कोटेशन एवं निपटान निर्णय')}")
        _show_decision(claim, settings)


def _show_banner(claim):
    if claim["status"] == "escalated":
        flags = "".join(f"<li>{escape(str(f))}</li>" for f in claim["flags"])
        banner = f'<div class="banner bad"><h3>🚨 Tier-2 Adjuster Review Required</h3><div>This claim could not be decided safely by the system. No offer has been made.</div><ul>{flags}</ul></div>'
    elif claim["status"] == "rejected":
        banner = '<div class="banner bad"><h3>❌ Claim Rejected by Adjuster</h3><div>This claim was reviewed by an adjuster and declined.</div></div>'
    else:
        title = "Settled via Straight-Through Processing" if claim["status"] == "settled" else "Eligible for Instant Straight-Through Settlement"
        banner = f'<div class="banner ok"><h3>✅ {title}</h3><div>Confidence, policy and fraud checks passed. Offers are set by fixed rules, never by the AI.</div></div>'
    st.markdown(banner, unsafe_allow_html=True)


# Summary


def _show_summary(claim, settings):
    claim_id = st.session_state.get("cid", "")
    overview, status = st.columns([1.7, 1], gap="large", vertical_alignment="center")
    with overview:
        level, label = cards.certainty_level(claim["conf"], settings.rails["min_conf"])
        reference = " · " + escape(claim_id) if claim_id else ""
        auto_badge = ""
        if claim.get("claimed") == "auto":
            auto_badge = f' <span class="pill ok" style="margin:0 0 0 6px">🤖 {tr("AI Auto-Detected", "एआई द्वारा स्वतः पहचान")}</span>'
        st.markdown(f'<div class="story-k">Claim summary{reference}{auto_badge}</div><div class="story-h">{escape(_damage_headline(claim))}</div>'
                    f'<div class="story-sub">Repair estimate <b>{inr(claim["gross"])}</b> · Net claim <b>{inr(claim["net"])}</b> · <span class="pill {level}" style="margin:0">{label} {claim["conf"]}%</span></div>', unsafe_allow_html=True)
    with status:
        _show_status(claim, claim_id)


def _damage_headline(claim):
    parts = list(dict.fromkeys(str(i["part"]).title() for i in claim["items"]))
    more = f" +{len(parts) - 3} more" if len(parts) > 3 else ""
    return ", ".join(parts[:3]) + more + " damaged"


def _show_status(claim, claim_id):
    if claim["status"] == "escalated":
        st.markdown(f'<div class="story-k">Status</div><div class="story-amt" style="font-size:1.4rem">🚨 Sent to an adjuster</div><div class="story-note">Reference {escape(claim_id) or "pending"}. A human adjuster will review. You can approve this in the Adjuster dashboard tab.</div>', unsafe_allow_html=True)
    elif claim["status"] == "rejected":
        st.markdown('<div class="story-k">Status</div><div class="story-amt" style="font-size:1.4rem;color:var(--bad)">❌ Claim Rejected</div><div class="story-note">An adjuster declined this claim.</div>', unsafe_allow_html=True)
    elif claim["status"] == "settled":
        receipt = st.session_state.get("receipt")
        note = f"Paid · {escape(receipt['id'])}" if receipt else "Deal confirmed. Enter your UPI ID below to get paid."
        st.markdown(f'<div class="story-k">Settlement</div><div class="story-amt" style="color:var(--ok)">{inr(claim["amount"])}</div><div class="story-note">{note}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="story-k">Instant cash offer</div><div class="story-amt">{inr(claim["offer"])}</div>', unsafe_allow_html=True)
        if st.button(f"Accept {inr(claim['offer'])}", type="primary", key="story_accept", width="stretch"):
            _accept_offer(claim, "accepted offer")
            st.rerun()
        st.markdown('<div class="story-note">Want more? Negotiate in the chat below.</div>', unsafe_allow_html=True)


def _show_damage(claim, settings):
    st.markdown("#### Damage breakdown")
    st.markdown(cards.part_chips(claim["items"]), unsafe_allow_html=True)
    risk = f'<div class="lbl">Risk score {claim["risk"]}/100</div>' if settings.is_admin else ""
    st.markdown(cards.certainty_meter(claim["conf"], settings.rails["min_conf"]) + risk, unsafe_allow_html=True)
    if "img" in st.session_state:
        photo, whole_photo_box = st.session_state.img
        photo, box_count = draw_damage_boxes(photo, claim["items"], whole_photo_box)
        st.image(photo, caption="Where the AI sees damage", width=420)
        if box_count:
            st.markdown('<div class="legend"><span class="sev-dot" style="background:#22A55A"></span>Minor &nbsp; <span class="sev-dot" style="background:#F59E0B"></span>Moderate &nbsp; <span class="sev-dot" style="background:#EF4444"></span>Severe</div>', unsafe_allow_html=True)
    if claim["notes"]:
        st.caption(claim["notes"])


# Decision


def _show_decision(claim, settings):
    if claim["status"] == "escalated":
        st.info(tr("ℹ️ **Claim Under Review by Adjuster**: An in-person surveyor or desk adjuster is reviewing this file. No automated payment will be made until human inspection is completed.", "ℹ️ **दावा सर्वेयर समीक्षाधीन है**: अधिकृत सर्वेयर द्वारा निरीक्षण किया जा रहा है। मानव पुष्टि के बाद ही भुगतान स्वीकृत होगा।"))
    elif claim["status"] == "rejected":
        st.error(tr("❌ **Claim Rejected**: An insurance adjuster reviewed this file and determined no payout is due.", "❌ **दावा अस्वीकृत**: सर्वेयर द्वारा समीक्षा के उपरांत यह दावा अस्वीकृत कर दिया गया है।"))
    elif claim["status"] == "settled" and st.session_state.get("receipt"):
        _show_receipt(st.session_state.receipt)
    elif claim["status"] == "settled":
        _show_payout_form(claim)
    elif claim["status"] == "negotiating":
        cash, garage = st.columns(2, gap="medium")
        with cash, st.container(border=True):
            _show_cash_option(claim)
        with garage, st.container(border=True):
            _show_garage_option(claim)
        with st.expander(tr("💬 Discuss Offer / Counteroffer with AI Adjuster", "💬 प्रस्ताव पर चर्चा / प्रति-प्रस्ताव करें")):
            _show_chat(claim, settings)


def _show_receipt(receipt):
    if not st.session_state.get("balloons_shown"):
        st.balloons()
        st.session_state.balloons_shown = True
    st.markdown(cards.payout_card(receipt), unsafe_allow_html=True)

    download, restart = st.columns([1.4, 1])
    with download:
        st.download_button(
            label=tr("📥 Download Official Settlement Receipt", "📥 आधिकारिक निपटान रसीद डाउनलोड करें"),
            data=cards.receipt_text(receipt),
            file_name=f"AutoSettle_Receipt_{st.session_state.get('cid', 'C1')}.txt",
            mime="text/plain",
            type="primary",
            width="stretch",
        )
    with restart:
        if st.button(tr("🔄 Run Next Claim Demo", "🔄 अगला दावा डेमो चलाएं"), type="secondary", width="stretch"):
            st.session_state.claim = None
            for key in ("receipt", "img", "sample_active"):
                st.session_state.pop(key, None)
            st.rerun()


def _show_payout_form(claim):
    """For a claim settled in the chat, or with the Accept button in the summary."""
    st.success(f"Deal confirmed: {inr(claim['amount'])}")
    upi_id = st.text_input("UPI ID for instant payout (simulated)", value=DEMO_UPI_ID)
    if st.button("Disburse payment via UPI", type="primary"):
        if re.fullmatch(UPI_ID_FORMAT, upi_id):
            _pay(claim, upi_id)
            st.rerun()
        st.error("Please enter a valid UPI ID (e.g. name@bank).")


def _show_cash_option(claim):
    st.markdown(f'<span class="pill ok">⚡ {tr("Recommended: Instant Settlement", "अनुशंसित: त्वरित नकद निपटान")}</span><div class="story-amt" style="color:var(--ok);margin:8px 0">{inr(claim["offer"])}</div>', unsafe_allow_html=True)
    st.markdown(f"""
- **{tr("Instant UPI transfer", "त्वरित UPI ट्रांसफर")}** {tr("directly to your bank account", "सीधे आपके बैंक खाते में")}
- **{tr("Zero garage downtime:", "गैराज प्रतीक्षा शून्य:")}** {tr("Fix on your own schedule or keep the cash", "अपनी सुविधानुसार मरम्मत करवाएं या नकद रखें")}
- **{tr("100% paperless:", "100% पेपरलेस:")}** {tr("Straight-through approval in under 60 seconds", "60 सेकंड से कम में स्वचालित स्वीकृति")}
""")
    upi_id = st.text_input(tr("Enter UPI ID for instant credit", "तुरंत भुगतान के लिए UPI ID दर्ज करें"), value=DEMO_UPI_ID, key="instant_upi").strip()
    if st.button(f"⚡ {tr('Accept', 'स्वीकार करें')} {inr(claim['offer'])} & {tr('Disburse Now', 'तुरंत भुगतान लें')}", type="primary", width="stretch"):
        if re.fullmatch(UPI_ID_FORMAT, upi_id):
            _accept_offer(claim, "Instant Cash Settlement")
            _pay(claim, upi_id)
            st.rerun()
        st.error(tr("Please enter a valid UPI ID (e.g. name@bank) to receive your payment.", "कृपया भुगतान प्राप्त करने के लिए वैध UPI ID दर्ज करें।"))


def _show_garage_option(claim):
    st.markdown(f'<span class="pill warn">🛠️ {tr("Traditional Garage Route", "पारंपरिक गैराज मार्ग")}</span><div class="story-amt" style="margin:8px 0">{inr(claim["net"])}</div>', unsafe_allow_html=True)
    st.markdown(f"""
- {tr("Prefer taking your car to an authorized network garage?", "क्या आप अधिकृत नेटवर्क गैराज में मरम्मत कराना चाहते हैं?")}
- {tr("Disagree with AI assessment or suspect hidden internal damage?", "क्या आप एआई मूल्यांकन से असहमत हैं या आंतरिक क्षति की आशंका है?")}
- {tr("Request an on-site physical inspection by an IRDAI-licensed surveyor.", "आईआरडीएआई-लाइसेंस प्राप्त सर्वेयर द्वारा मौके पर निरीक्षण का अनुरोध करें।")}
""")
    st.markdown("<div style='height:36px'></div>", unsafe_allow_html=True)
    if st.button(tr("Request In-Person Adjuster Review", "सर्वेयर द्वारा प्रत्यक्ष निरीक्षण का अनुरोध करें"), type="secondary", width="stretch"):
        claim["status"] = "escalated"
        claim["flags"].append("Customer requested in-person surveyor inspection over cash settlement")
        claims_db.update_claim(st.session_state.cid, state="Needs review", detail="ESCALATED: In-person surveyor requested")
        claims_db.log("DECISION", "ESCALATED: Customer requested in-person surveyor inspection")
        st.rerun()


def _accept_offer(claim, how):
    claim["status"] = "settled"
    claim["amount"] = claim["offer"]
    claims_db.log("DECISION", f"SETTLED at {inr(claim['offer'])} ({how})")


def _pay(claim, upi_id):
    """Simulated: no money moves."""
    amount = claim["amount"]
    saved = claim["gross"] - amount
    hidden_upi_id = "**" + upi_id[2:]
    claims_db.update_claim(st.session_state.cid, state="Auto-settled", detail="SETTLED", paid=amount, saved=saved)
    claims_db.log("PAYOUT", f"Simulated UPI transfer of {inr(amount)} to {hidden_upi_id}")
    st.session_state.receipt = {
        "id": "TXN" + hashlib.sha1(f"{st.session_state.cid}{time.time()}".encode()).hexdigest()[:10].upper(),
        "ts": time.strftime("%d %b %Y, %H:%M:%S"),
        "to": hidden_upi_id,
        "amt": amount,
        "garage": claim["gross"],
        "saved": saved,
    }


# Chat


def _show_chat(claim, settings):
    st.caption(tr("Interactive settlement negotiation bounded by strict insurer financial limits (75%–90%).", "बीमा कंपनी के निश्चित वित्तीय नियमों (75%–90%) के तहत स्वचालित बातचीत।"))
    for sender, message in st.session_state.chat:
        with st.chat_message(sender):
            st.write(message)

    st.caption(tr("Quick Response / Counteroffer Options:", "त्वरित प्रति-प्रस्ताव विकल्प:"))
    replies = _quick_replies(claim)
    for column, (key, label, message) in zip(st.columns(len(replies)), replies):
        kind = "primary" if key == "qr_accept" else "secondary"
        if column.button(label, key=f"btn_qr_{key}", type=kind, width="stretch"):
            _send(claim, message, settings)

    with st.form("chat_counter_form", clear_on_submit=True):
        message = st.text_input(tr("Or type a custom message or counteroffer", "या अपना संदेश या प्रति-प्रस्ताव लिखें"), placeholder="e.g. Can you do ₹5,200?").strip()
        if st.form_submit_button(tr("Send Counteroffer", "प्रति-प्रस्ताव भेजें"), type="secondary") and message:
            _send(claim, message, settings)


def _quick_replies(claim):
    """(key, button label, message sent) for replies that stay inside the approved range."""
    offer, highest = claim["offer"], claim["hi"]
    middle = round((offer + highest) / 2 / 10) * 10
    top = int(highest // 10 * 10)
    replies = [("qr_accept", f"Accept {inr(offer)}", "I accept your offer")]
    if middle > offer + 1:
        replies.append(("qr_mid", f"Ask for {inr(middle)}", f"Can you do ₹{middle}?"))
    if top > offer + 1 and top != middle:
        replies.append(("qr_top", f"Ask for {inr(top)}", f"Can you do ₹{top}?"))
    replies.append(("qr_human", "Talk to a person", "I would like to talk to a person"))
    return replies


def _send(claim, message, settings):
    """Show the customer's message and a typing indicator, then add the rule-based reply."""
    st.session_state.chat.append(("user", message))
    claims_db.log("CUSTOMER", message)
    st.chat_message("user").write(message)
    with st.chat_message("assistant"):
        st.markdown('<div class="typing"><i></i><i></i><i></i></div>', unsafe_allow_html=True)
        reply = core.negotiate(claim, message, settings.rails)
        if is_hindi():
            reply = vision.translate_hi(reply, settings.model)
        else:
            time.sleep(0.7)  # so the reply feels conversational; a translation already takes a moment
    st.session_state.chat.append(("assistant", reply))

    if claim["status"] == "settled":
        claims_db.log("DECISION", f"SETTLED at {inr(claim['amount'])}")
    elif claim["status"] == "escalated":
        claims_db.log("DECISION", "ESCALATED: " + claim["flags"][-1])
    else:
        claims_db.log("OFFER", f"round {claim['round']} offer {inr(claim['offer'])}")
    st.rerun()
