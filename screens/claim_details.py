"""The detail under a claim: the price breakdown, the AI's report, and cash against a garage repair."""
from html import escape

import streamlit as st

from core import inr
from language import DAMAGE_HI, PARTS_HI, SEVERITY_HI, is_hindi, tr, word
from screens.icons import heading


def show(claim, rails, has_offer=True):
    price, report = st.columns([1.3, 1], gap="medium")
    with price, st.container(key="card_price"):
        st.markdown(heading("price", tr("Price breakdown", "कीमत का विवरण")) + _part_table(claim) + _deductions(claim, rails, has_offer), unsafe_allow_html=True)
        st.caption(tr("Fixed rules and a sample price list set every figure, not the AI.", "हर राशि तय नियमों और नमूना मूल्य सूची से निकलती है, एआई से नहीं।"))
    with report, st.container(key="card_report"):
        st.markdown(heading("scan", tr("AI report", "एआई रिपोर्ट")) + _certainty_meter(claim, rails["min_conf"]), unsafe_allow_html=True)
        if claim["notes"] and not is_hindi():  # the AI writes its notes in English
            st.markdown(f'<p class="quote">{escape(claim["notes"])}</p>', unsafe_allow_html=True)


def _part_table(claim):
    heads = [tr("Part", "हिस्सा"), tr("Parts", "पुर्जे"), tr("Labour", "मज़दूरी"), tr("Estimate", "अनुमान"), tr("Share", "भाग")]
    rows = ""
    for item in claim["items"]:
        about = f'{word(item["type"], DAMAGE_HI).lower()}, {word(item["severity"], SEVERITY_HI).lower()}'
        rows += (f'<tr><td><span class="dot {escape(item["severity"])}"></span><b>{escape(word(item["part"], PARTS_HI))}</b> <small>{escape(about)}</small></td>'
                 f'<td>{inr(item["parts_cost"])}</td><td>{inr(item["labour"])}</td><td>{inr(item["est"])}</td><td>{item["est"] / (claim["gross"] or 1):.0%}</td></tr>')
    total = f'<tr class="sum"><td>{tr("Repair estimate", "मरम्मत का अनुमान")}</td><td>{inr(claim["parts"])}</td><td>{inr(claim["labour"])}</td><td>{inr(claim["gross"])}</td><td></td></tr>'
    return f'<div class="wide"><table class="parts-table"><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody>{rows}{total}</tbody></table></div>'


def _deductions(claim, rails, has_offer):
    """From the repair estimate to the claim value."""
    _, depreciation = full_garage_bill(claim)
    rows = [
        (tr(f"Car's age: {claim['dep']:.0%} already taken off parts", f"कार की उम्र: पुर्जों से {claim['dep']:.0%} पहले ही घटाया गया"), inr(depreciation), "quiet"),
        (tr("Your share under the policy", "पॉलिसी में आपका हिस्सा"), "−" + inr(min(claim["excess"], claim["gross"])), ""),
        (tr("Claim value", "दावे का मूल्य"), inr(claim["net"]), "sum"),
    ]
    if has_offer:
        rows.append((tr(f"Cash range we can approve ({rails['lo']:.0%} to {rails['hi']:.0%})", f"स्वीकृत नकद सीमा ({rails['lo']:.0%} से {rails['hi']:.0%})"),
                     tr(f"{inr(claim['lo'])} to {inr(claim['hi'])}", f"{inr(claim['lo'])} से {inr(claim['hi'])}"), ""))
    return '<dl class="bill">' + "".join(f'<div class="{css}"><dt>{label}</dt><dd>{value}</dd></div>' for label, value, css in rows) + "</dl>"


def full_garage_bill(claim):
    """(repair bill with new parts, amount taken off for the car's age)"""
    depreciation = claim["parts"] / (1 - claim["dep"]) * claim["dep"] if claim["dep"] < 1 else 0
    return claim["gross"] + depreciation, depreciation


def _certainty(confidence, minimum):
    """(css class, label) for an AI confidence score"""
    if confidence >= max(85, minimum + 10):
        return "good", tr("High certainty", "अधिक निश्चित")
    if confidence >= minimum:
        return "wait", tr("Moderate certainty", "मध्यम निश्चित")
    return "stop", tr("Low certainty", "कम निश्चित")


def _certainty_meter(claim, minimum):
    confidence, (low, high) = claim["conf"], claim["band"]
    level, label = _certainty(confidence, minimum)
    found = tr("The AI found the damaged parts by itself.", "एआई ने खराब हिस्से खुद पहचाने।") if claim.get("claimed") == "auto" else ""
    return f'''<div class="meter"><p><strong>{confidence}%</strong> {label}</p>
<div class="track"><i class="{level}" style="width:{confidence}%"></i><u style="left:{minimum}%"></u></div>
<p class="small">{tr(f"An instant offer needs at least {minimum:.0f}%. At this certainty, the claim value could be {inr(low)} to {inr(high)}.",
                     f"तुरंत प्रस्ताव के लिए कम से कम {minimum:.0f}% चाहिए। इस निश्चितता पर दावे का मूल्य {inr(low)} से {inr(high)} हो सकता है।")} {found}</p></div>'''


def show_comparison(claim):
    garage_bill, _ = full_garage_bill(claim)
    saved = max(0, garage_bill - claim["offer"])
    share = min(1, claim["offer"] / (garage_bill or 1))
    st.markdown(f'''<div class="split-head">{heading("compare", tr("Cash now or garage repair", "अभी नकद या गैराज में मरम्मत"))}
<span class="state good">{tr(f"Insurer saves {inr(saved)} ({1 - share:.0%})", f"बीमाकर्ता की बचत {inr(saved)} ({1 - share:.0%})")}</span></div>
<div class="bars"><div class="row"><span>{tr("Cash now", "अभी नकद")}</span><div class="track"><i class="good" style="width:{share:.0%}"></i></div><b>{inr(claim["offer"])}</b><em>{tr("paid when you accept", "स्वीकार करते ही भुगतान")}</em></div>
<div class="row"><span>{tr("Garage bill", "गैराज का बिल")}</span><div class="track"><i class="info" style="width:100%"></i></div><b>{inr(garage_bill)}</b><em>{tr("10 to 14 days (assumed)", "10 से 14 दिन (अनुमानित)")}</em></div></div>
<p class="small">{tr(f"With a garage repair, up to your claim value of {inr(claim['net'])} goes towards the bill. That is more than the cash offer, but a person inspects the car first.",
                     f"गैराज में मरम्मत पर आपके दावे के मूल्य {inr(claim['net'])} तक की राशि बिल में लगती है। यह नकद प्रस्ताव से अधिक है, पर पहले कोई व्यक्ति कार की जाँच करता है।")}</p>''', unsafe_allow_html=True)


def duration(seconds):
    """'48 seconds' or '3 min 5 s'"""
    minutes, rest = divmod(round(seconds), 60)
    if not minutes:
        return tr(f"{rest} seconds", f"{rest} सेकंड")
    return tr(f"{minutes} min {rest} s", f"{minutes} मिनट {rest} सेकंड")
