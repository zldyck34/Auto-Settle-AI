"""Pieces shared by the claim screens. Nothing here changes a claim."""
from html import escape

import streamlit as st

from core import inr
from language import DAMAGE_HI, PARTS_HI, SEVERITY_HI, tr, word
from screens.photo_view import damage_photo


def show_damage(claim, show_prices=True):
    st.markdown(f'<div class="claim-head">{tr("Claim", "दावा")} <b>{escape(str(st.session_state.get("cid", "")))}</b></div>', unsafe_allow_html=True)
    if "img" in st.session_state:
        photo, whole_photo_box = st.session_state.img
        st.markdown(damage_photo(photo, claim["items"], whole_photo_box, show_prices), unsafe_allow_html=True)
        if show_prices:
            st.caption(tr("Repair cost of each damaged part", "हर खराब हिस्से की मरम्मत का खर्च"))
    else:
        st.markdown(f'<ul class="parts">{"".join(f"<li>{_item_name(i)}</li>" for i in claim["items"])}</ul>', unsafe_allow_html=True)


def _item_name(item):
    return f'<b>{escape(word(item["part"], PARTS_HI))}</b> {escape(word(item["type"], DAMAGE_HI).lower())}, {escape(word(item["severity"], SEVERITY_HI).lower())}'


def bill(claim):
    """From repair cost to cash offer, one line at a time."""
    excess = min(claim["excess"], claim["gross"])
    rows = "".join(_row(_item_name(i), inr(i["est"])) for i in claim["items"])
    rows += _row(tr("Repair estimate", "मरम्मत का अनुमान"), inr(claim["gross"]), "sum")
    rows += _row(tr("Your share under the policy", "पॉलिसी में आपका हिस्सा"), "−" + inr(excess))
    rows += _row(tr("Claim value", "दावे का मूल्य"), inr(claim["net"]), "sum")
    share = claim["offer"] / claim["net"] * 100 if claim["net"] else 0
    rows += _row(tr(f"Cash offer now ({share:.0f}% of claim value)", f"अभी नकद प्रस्ताव (दावे के मूल्य का {share:.0f}%)"), inr(claim["offer"]), "sum total")
    note = tr(f"Part prices include {claim['dep']:.0%} off for the car's age. Fixed rules set every figure, not the AI.",
              f"पुर्जों की कीमत में कार की उम्र के लिए {claim['dep']:.0%} की कटौती शामिल है। हर राशि तय नियमों से निकलती है, एआई से नहीं।")
    return f'<dl class="bill">{rows}</dl><p class="small">{note}</p>'


def _row(label, value, css=""):
    return f'<div class="{css}"><dt>{label}</dt><dd>{value}</dd></div>'


def offer_dial(title, amount, claim):
    """A speedometer: how much of the claim value the cash amount is."""
    share = min(1, amount / claim["net"]) if claim["net"] else 0
    arc = "M14 104A90 90 0 0 1 194 104"
    note = tr(f"{share:.0%} of your claim value", f"आपके दावे के मूल्य का {share:.0%}")
    return (f'<div class="dial"><svg viewBox="0 0 208 114" aria-hidden="true"><path class="track" d="{arc}"/>'
            f'<path class="reading" pathLength="100" stroke-dasharray="{share * 100:.0f} 200" d="{arc}"/></svg>'
            f'<div><h2>{title}</h2><strong>{inr(amount)}</strong></div><p>{note}</p></div>')


def show_insurer_details(claim, rails):
    garage_bill, depreciation = _full_garage_bill(claim)
    rows = [
        ("AI confidence", f"{claim['conf']}% (minimum {rails['min_conf']:.0f}%)"),
        ("Risk score", f"{claim['risk']} of 100"),
        ("Approved cash range", f"{inr(claim['lo'])} to {inr(claim['hi'])}"),
        ("Estimate range", f"{inr(claim['band'][0])} to {inr(claim['band'][1])}"),
        ("Parts and labour", f"{inr(claim['parts'])} + {inr(claim['labour'])}"),
        ("Garage bill with new parts", inr(garage_bill)),
        ("Taken off for the car's age", inr(depreciation)),
        ("Saved against that garage bill", inr(max(0, garage_bill - (claim["amount"] or claim["offer"])))),
    ]
    facts = "".join(_row(label, value) for label, value in rows)
    flags = "".join(f"<li>{escape(str(flag))}</li>" for flag in claim["flags"])
    st.markdown(f'<dl class="bill">{facts}</dl>{f"<ul>{flags}</ul>" if flags else ""}', unsafe_allow_html=True)
    if claim["notes"]:
        st.caption(f"AI notes: {claim['notes']}")


def _full_garage_bill(claim):
    """(repair bill with new parts, amount taken off for the car's age)"""
    depreciation = claim["parts"] / (1 - claim["dep"]) * claim["dep"] if claim["dep"] < 1 else 0
    return claim["gross"] + depreciation, depreciation


def receipt_card(receipt):
    rows = (_row(tr("Sent to", "प्राप्तकर्ता"), escape(receipt["to"])) + _row(tr("Claim", "दावा"), escape(receipt["claim"]))
            + _row(tr("Reference", "संदर्भ"), receipt["id"]) + _row(tr("Date", "तारीख"), receipt["ts"]))
    return f'''<div class="paid"><svg viewBox="0 0 52 52" aria-hidden="true"><path d="M14 27l8 8 16-17"/></svg>
<h2>{tr("Paid", "भुगतान हुआ")}</h2><strong>{inr(receipt["amt"])}</strong></div>
<dl class="bill receipt">{rows}</dl><p class="small">{tr("This is a demo. No real money was sent.", "यह डेमो है। असली पैसा नहीं भेजा गया।")}</p>'''


def receipt_text(receipt):
    lines = [
        (tr("Claim", "दावा"), receipt["claim"]),
        (tr("Reference", "संदर्भ"), receipt["id"]),
        (tr("Date", "तारीख"), receipt["ts"]),
        (tr("Sent to", "प्राप्तकर्ता"), receipt["to"]),
        (tr("Repair estimate", "मरम्मत का अनुमान"), inr(receipt["garage"])),
        (tr("Cash paid", "नकद भुगतान"), inr(receipt["amt"])),
    ]
    note = tr("Demo receipt. No real money was sent.", "डेमो रसीद। असली पैसा नहीं भेजा गया।")
    return "AUTO-SETTLE AI\n\n" + "\n".join(f"{label}: {value}" for label, value in lines) + f"\n\n{note}\n"
