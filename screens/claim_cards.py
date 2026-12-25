"""Pieces shared by the claim screens. Nothing here changes a claim."""
from html import escape

import streamlit as st

from core import inr
from language import DAMAGE_HI, PARTS_HI, SEVERITY_HI, tr, word
from screens import claim_details
from screens.icons import heading
from screens.photo_view import damage_photo


def show_damage(claim, show_prices=True):
    st.markdown(f'<div class="claim-head">{tr("Claim", "दावा")} <b>{escape(st.session_state.get("code", ""))}</b><span>{tr("Keep this number to come back later", "बाद में लौटने के लिए यह संख्या रखें")}</span></div>', unsafe_allow_html=True)
    if "img" in st.session_state:
        photo, whole_photo_box = st.session_state.img
        st.markdown(damage_photo(photo, claim["items"], whole_photo_box, show_prices), unsafe_allow_html=True)
        legend = "".join(f'<li class="{severity}">{word(severity, SEVERITY_HI)}</li>' for severity in SEVERITY_HI)
        st.markdown(f'<ul class="legend">{legend}</ul>', unsafe_allow_html=True)
    else:
        st.markdown(f'<ul class="parts">{"".join(f"<li>{_item_name(i)}</li>" for i in claim["items"])}</ul>', unsafe_allow_html=True)


def _item_name(item):
    return f'<b>{escape(word(item["part"], PARTS_HI))}</b> {escape(word(item["type"], DAMAGE_HI).lower())}, {escape(word(item["severity"], SEVERITY_HI).lower())}'


def _row(label, value, css=""):
    return f'<div class="{css}"><dt>{label}</dt><dd>{value}</dd></div>'


def offer_dial(title, amount, claim):
    """A speedometer: how much of the claim value the cash amount is."""
    share = min(1, amount / claim["net"]) if claim["net"] else 0
    arc = "M14 104A90 90 0 0 1 194 104"
    note = tr(f"{share:.0%} of your claim value", f"आपके दावे के मूल्य का {share:.0%}")
    return (f'<div class="dial"><svg viewBox="0 0 208 114" aria-hidden="true"><defs><linearGradient id="sweep"><stop stop-color="#7C9CFF"/><stop offset=".55" stop-color="#B79CFF"/><stop offset="1" stop-color="#FFC46B"/></linearGradient></defs><path class="track" d="{arc}"/>'
            f'<path class="reading" pathLength="100" stroke-dasharray="{share * 100:.0f} 200" d="{arc}"/></svg>'
            f'<div><h2>{title}</h2><strong>{inr(amount)}</strong></div><p>{note}</p></div>')


def show_insurer_details(claim, rails):
    rows = [
        ("Risk score", f"{claim['risk']} of 100"),
        ("Bargaining rounds used", f"{claim['round']} of {rails['max_rounds']}"),
    ]
    facts = "".join(_row(label, value) for label, value in rows)
    flags = "".join(f"<li>{escape(str(flag))}</li>" for flag in claim["flags"])
    with st.container(key="card_insurer"):
        st.markdown(f'{heading("chart", "For the insurer only")}<dl class="bill">{facts}</dl>{f"<ul>{flags}</ul>" if flags else ""}', unsafe_allow_html=True)


def receipt_card(receipt):
    rows = (_row(tr("Sent to", "प्राप्तकर्ता"), escape(receipt["to"])) + _row(tr("Claim", "दावा"), escape(receipt["claim"]))
            + _row(tr("Reference", "संदर्भ"), receipt["id"]) + _row(tr("Date", "तारीख"), receipt["ts"])
            + _row(tr("Time from claim to payment", "दावे से भुगतान तक समय"), claim_details.duration(receipt["seconds"])))
    return f'''<div class="paid"><svg viewBox="0 0 52 52" aria-hidden="true"><path d="M14 27l8 8 16-17"/></svg>
<h2>{tr("Paid", "भुगतान हुआ")}</h2><strong>{inr(receipt["amt"])}</strong></div>
<dl class="bill receipt">{rows}</dl>'''


def receipt_text(receipt):
    lines = [
        (tr("Claim", "दावा"), receipt["claim"]),
        (tr("Reference", "संदर्भ"), receipt["id"]),
        (tr("Date", "तारीख"), receipt["ts"]),
        (tr("Sent to", "प्राप्तकर्ता"), receipt["to"]),
        (tr("Time from claim to payment", "दावे से भुगतान तक समय"), claim_details.duration(receipt["seconds"])),
        (tr("Repair estimate", "मरम्मत का अनुमान"), inr(receipt["garage"])),
        (tr("Cash paid", "नकद भुगतान"), inr(receipt["amt"])),
    ]
    note = tr("Demo receipt. No real money was sent.", "डेमो रसीद। असली पैसा नहीं भेजा गया।")
    return "AUTO-SETTLE AI\n\n" + "\n".join(f"{label}: {value}" for label, value in lines) + f"\n\n{note}\n"
