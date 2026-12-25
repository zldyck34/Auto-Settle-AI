"""The full detail under a claim: what the AI found, where the price comes from, and cash against garage."""
from html import escape

import streamlit as st

from core import inr
from language import DAMAGE_HI, PARTS_HI, SEVERITY_HI, tr, word


def show(claim, rails, has_offer=True):
    with st.container(key="details"):
        found, money = st.columns(2, gap="large")
        with found:
            _show_findings(claim, rails)
        with money:
            _show_money(claim, rails, has_offer)
        st.markdown("### " + tr("Where the estimate comes from", "अनुमान कैसे निकला"))
        st.markdown(_part_table(claim), unsafe_allow_html=True)
        st.caption(tr("Fixed pricing rules and a sample price list set every figure, not the AI.", "हर राशि तय नियमों और एक नमूना मूल्य सूची से निकलती है, एआई से नहीं।"))
        if has_offer:
            st.markdown(_cash_or_garage(claim), unsafe_allow_html=True)


# What the AI found


def _show_findings(claim, rails):
    st.markdown("### " + tr("What the AI found", "एआई ने क्या पाया"))
    chips = "".join(f'<li class="{escape(i["severity"])}"><b>{_part(i)}</b> {_damage(i)}, {_severity(i).lower()}</li>' for i in claim["items"])
    auto = f'<p class="small">{tr("The AI found the damaged parts by itself.", "एआई ने खराब हिस्से खुद पहचाने।")}</p>' if claim.get("claimed") == "auto" else ""
    st.markdown(f'<ul class="chips">{chips}</ul>{auto}{_certainty_meter(claim["conf"], rails["min_conf"])}', unsafe_allow_html=True)
    if claim["notes"] and claim["notes"].isascii() and tr("english", "") == "english":  # the AI writes its notes in English
        st.caption(f"AI notes: {claim['notes']}")


def _part(item):
    return escape(word(item["part"], PARTS_HI))


def _damage(item):
    return escape(word(item["type"], DAMAGE_HI).lower())


def _severity(item):
    return escape(word(item["severity"], SEVERITY_HI))


def certainty(confidence, minimum):
    """(css class, label) for an AI confidence score"""
    if confidence >= max(85, minimum + 10):
        return "good", tr("High", "अधिक")
    if confidence >= minimum:
        return "wait", tr("Moderate", "मध्यम")
    return "stop", tr("Low, needs review", "कम, जाँच ज़रूरी")


def _certainty_meter(confidence, minimum):
    level, label = certainty(confidence, minimum)
    return f'''<div class="meter"><div><span>{tr("AI certainty", "एआई की निश्चितता")}</span><b>{label}, {confidence}%</b></div>
<div class="track"><i class="{level}" style="width:{confidence}%"></i><u style="left:{minimum}%"></u></div>
<p class="small">{tr(f"The line marks {minimum:.0f}%, the minimum for an instant offer.", f"रेखा {minimum:.0f}% दिखाती है, जो तुरंत प्रस्ताव के लिए न्यूनतम है।")}</p></div>'''


# Money


def full_garage_bill(claim):
    """(repair bill with new parts, amount taken off for the car's age)"""
    depreciation = claim["parts"] / (1 - claim["dep"]) * claim["dep"] if claim["dep"] < 1 else 0
    return claim["gross"] + depreciation, depreciation


def _show_money(claim, rails, has_offer):
    garage_bill, depreciation = full_garage_bill(claim)
    rows = [
        (tr("Garage bill with new parts", "नए पुर्जों के साथ गैराज का बिल"), inr(garage_bill), ""),
        (tr(f"Car's age ({claim['dep']:.0%} off parts)", f"कार की उम्र (पुर्जों पर {claim['dep']:.0%} कटौती)"), "−" + inr(depreciation), ""),
        (tr("Your share under the policy", "पॉलिसी में आपका हिस्सा"), "−" + inr(min(claim["excess"], claim["gross"])), ""),
        (tr("Claim value", "दावे का मूल्य"), inr(claim["net"]), "sum"),
    ]
    if has_offer:
        rows.append((tr(f"Approved cash range ({rails['lo']:.0%} to {rails['hi']:.0%})", f"स्वीकृत नकद सीमा ({rails['lo']:.0%} से {rails['hi']:.0%})"),
                     tr(f"{inr(claim['lo'])} to {inr(claim['hi'])}", f"{inr(claim['lo'])} से {inr(claim['hi'])}"), ""))
        amount = claim["amount"] or claim["offer"]
        share = amount / claim["net"] if claim["net"] else 0
        rows.append((tr(f"Cash offer ({share:.0%} of claim value)", f"नकद प्रस्ताव (दावे के मूल्य का {share:.0%})"), inr(amount), "sum total"))
    st.markdown("### " + tr("Money summary", "राशि का सार"))
    st.markdown('<dl class="bill">' + "".join(f'<div class="{css}"><dt>{label}</dt><dd>{value}</dd></div>' for label, value, css in rows) + "</dl>", unsafe_allow_html=True)
    low, high = claim["band"]
    st.caption(tr(f"The AI's certainty puts the claim value between {inr(low)} and {inr(high)}.", f"एआई की निश्चितता के अनुसार दावे का मूल्य {inr(low)} और {inr(high)} के बीच है।"))


def _part_table(claim):
    heads = [tr("Part", "हिस्सा"), tr("Damage", "नुकसान"), tr("Severity", "गंभीरता"), tr("Parts", "पुर्जे"), tr("Labour", "मज़दूरी"), tr("Estimate", "अनुमान"), tr("Share", "भाग")]
    rows = ""
    for item in claim["items"]:
        share = item["est"] / (claim["gross"] or 1)
        rows += (f'<tr><td><b>{_part(item)}</b></td><td>{_damage(item)}</td><td><span class="dot {escape(item["severity"])}"></span>{_severity(item)}</td>'
                 f'<td>{inr(item["parts_cost"])}</td><td>{inr(item["labour"])}</td><td><b>{inr(item["est"])}</b></td>'
                 f'<td><div class="share"><i style="width:{share:.0%}"></i></div>{share:.0%}</td></tr>')
    total = (f'<tr class="sum"><td colspan="3">{tr("Repair estimate", "मरम्मत का अनुमान")}</td><td>{inr(claim["parts"])}</td><td>{inr(claim["labour"])}</td><td>{inr(claim["gross"])}</td><td></td></tr>')
    return f'<div class="wide"><table class="parts-table"><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody>{rows}{total}</tbody></table></div>'


def _cash_or_garage(claim):
    garage_bill, _ = full_garage_bill(claim)
    amount = claim["amount"] or claim["offer"]
    saved = max(0, garage_bill - amount)
    share = min(1, amount / (garage_bill or 1))
    return f'''<div class="compare"><div class="compare-head"><h3>{tr("Cash now or garage repair", "अभी नकद या गैराज में मरम्मत")}</h3>
<span class="state good">{tr(f"Insurer saves {inr(saved)} ({1 - share:.0%})", f"बीमाकर्ता की बचत {inr(saved)} ({1 - share:.0%})")}</span></div>
<div class="row"><span>{tr("Garage repair", "गैराज में मरम्मत")}</span><div class="track"><i style="width:100%"></i></div><b>{inr(garage_bill)}</b><em>{tr("about 10 to 14 days", "लगभग 10 से 14 दिन")}</em></div>
<div class="row now"><span>{tr("Cash now", "अभी नकद")}</span><div class="track"><i style="width:{share:.0%}"></i></div><b>{inr(amount)}</b><em>{tr("paid when you accept", "स्वीकार करते ही भुगतान")}</em></div>
<p class="small">{tr("The garage figure uses new parts and workshop labour. The 10 to 14 days is an assumption, not a measurement.", "गैराज की राशि में नए पुर्जे और मज़दूरी शामिल हैं। 10 से 14 दिन एक अनुमान है, मापा नहीं गया।")}</p></div>'''


def duration(seconds):
    """'48 seconds' or '3 min 5 s'"""
    minutes, rest = divmod(round(seconds), 60)
    if not minutes:
        return tr(f"{rest} seconds", f"{rest} सेकंड")
    return tr(f"{minutes} min {rest} s", f"{minutes} मिनट {rest} सेकंड")
