"""HTML for the claim page: tables, meters and cards. Nothing here changes a claim."""
from html import escape

import streamlit as st

from core import inr
from language import tr
from photos import SEVERITY_COLOURS

PART_ICONS = {"bumper": "🚗", "door": "🚪", "mirror": "🪞", "headlight": "💡", "fender": "🚙", "bonnet": "🚘", "windshield": "🪟", "grille": "🔲", "wheel": "🛞", "taillight": "🔦", "boot": "🧳"}
SEVERITY_LABELS = {"minor": "🟢 Minor", "moderate": "🟡 Moderate", "severe": "🔴 Severe"}


def _title(value):
    return escape(str(value).title())


def full_garage_bill(claim):
    """(repair bill with new parts, amount taken off for the car's age)"""
    depreciation = claim["parts"] / (1 - claim["dep"]) * claim["dep"] if claim["dep"] < 1 else 0
    return claim["gross"] + depreciation, depreciation


def certainty_level(confidence, minimum):
    """(css class, label) for an AI confidence score"""
    if confidence >= max(85, minimum + 10):
        return "ok", "High certainty"
    if confidence >= minimum:
        return "warn", "Moderate certainty"
    return "bad", "Low certainty: needs review"


def certainty_meter(confidence, minimum):
    """A bar for the AI's confidence, with a mark at the minimum needed for instant settlement."""
    level, label = certainty_level(confidence, minimum)
    return (f'<div class="meter"><div class="meter-top"><span class="lbl">AI certainty</span><span class="meter-val {level}">{label} · {confidence}%</span></div>'
            f'<div class="meter-track"><div class="meter-fill {level}" style="width:{confidence}%"></div><div class="meter-mark" style="left:{minimum}%" title="Minimum for instant settlement"></div></div>'
            f'<div class="meter-foot">Marker: minimum {minimum:.0f}% needed for instant settlement</div></div>')


def part_chips(items):
    chips = ""
    for i in items:
        severity = SEVERITY_LABELS.get(i["severity"], escape(str(i["severity"])))
        chips += f'<span class="chip">{PART_ICONS.get(i["part"], "🔧")} <b>{_title(i["part"])}</b> <i>|</i> {_title(i["type"])} <i>|</i> {severity}</span>'
    return chips


def part_table(claim):
    """Where every rupee of the repair estimate comes from."""
    rows = "".join(_part_row(i, claim["gross"] or 1) for i in claim["items"])
    excess = min(claim["excess"], claim["gross"])
    return ('<table class="ptable"><thead><tr><th>Part</th><th>Damage</th><th>Severity</th><th class="n">Parts</th><th class="n">Labour</th><th class="n">Estimate</th><th>Share</th></tr></thead><tbody>' + rows +
            f'<tr class="tot"><td colspan="5">Repair estimate (parts after {claim["dep"]*100:.0f}% depreciation + labour)</td><td class="n">{inr(claim["gross"])}</td><td></td></tr>'
            f'<tr><td colspan="5">Less policy excess</td><td class="n">−{inr(excess)}</td><td></td></tr>'
            f'<tr class="tot"><td colspan="5">Net claim value</td><td class="n">{inr(claim["net"])}</td><td></td></tr></tbody></table>')


def _part_row(item, gross):
    colour = SEVERITY_COLOURS.get(item["severity"], "#999")
    share = item["est"] / gross * 100
    return (f'<tr><td>{PART_ICONS.get(item["part"], "🔧")} <b>{_title(item["part"])}</b></td><td>{_title(item["type"])}</td>'
            f'<td><span class="sev-dot" style="background:{colour}"></span>{_title(item["severity"])}</td><td class="n">{inr(item["parts_cost"])}</td><td class="n">{inr(item["labour"])}</td>'
            f'<td class="n"><b>{inr(item["est"])}</b></td><td><div class="share"><div class="share-bar"><i style="width:{share:.0f}%"></i></div><span>{share:.0f}%</span></div></td></tr>')


def financial_summary(claim, rails):
    garage_bill, depreciation = full_garage_bill(claim)
    excess = min(claim["excess"], claim["gross"])
    return ('<div class="fgrid">' + _cell("Gross garage repair", inr(garage_bill)) + _cell("Depreciation", "−" + inr(depreciation)) + _cell("Policy deductible", "−" + inr(excess)) + "</div>"
            f'<div class="callout"><div class="lbl">Net claim value</div><div class="big">{inr(claim["net"])}</div></div>'
            f'<div class="callout"><div class="lbl">Approved settlement band ({rails["lo"]*100:.0f}% – {rails["hi"]*100:.0f}%)</div><div class="big">{inr(claim["lo"])} – {inr(claim["hi"])}</div></div>')


def _cell(label, value):
    return f'<div class="fcell"><div class="lbl">{label}</div><div class="val">{value}</div></div>'


def savings_card(claim):
    """Compares a normal garage repair with the instant cash offer."""
    garage_bill, _ = full_garage_bill(claim)
    offer = claim["offer"]
    saved = max(0, garage_bill - offer)
    saved_percent = round((saved / (garage_bill or 1)) * 100)
    offer_percent = min(100, round((offer / (garage_bill or 1)) * 100))
    note = tr("Traditional garage repair benchmark includes undepreciated parts + workshop labour. Auto-Settle provides 75%–90% instant cash, saving the insurer physical surveyor travel (~₹3,500) and garage markups while eliminating 10–14 days customer delay.",
              "पारंपरिक गैराज मरम्मत में बिना घिसाई के नए पुर्जे व मरम्मत खर्च शामिल हैं। ऑटो-सेटल 75%-90% नकद भुगतान करता है, जिससे बीमा कंपनी का सर्वेयर व गैराज कमीशन बचता है।")
    return ('<div class="savings-card">'
            f'<div class="savings-header"><span class="savings-title">💰 {tr("Customer & Insurer Savings Analysis", "वित्तीय एवं समय बचत विश्लेषण")}</span>'
            f'<span class="savings-badge">{tr("Save", "बचत")} {inr(saved)} ({saved_percent}%) &amp; {tr("10–14 Days", "10–14 दिन")}</span></div>'
            f'<div class="sbar-row"><span class="sbar-lbl">{tr("Traditional Garage Repair:", "पारंपरिक गैराज मरम्मत:")}</span>'
            '<div class="sbar-track"><div class="sbar-fill garage" style="width:100%"></div></div>'
            f'<span class="sbar-val">{inr(garage_bill)} &nbsp;·&nbsp; {tr("10–14 days in workshop", "10–14 दिन प्रतीक्षा")}</span></div>'
            f'<div class="sbar-row"><span class="sbar-lbl">{tr("Auto-Settle Instant Cash:", "त्वरित नकद निपटान:")}</span>'
            f'<div class="sbar-track"><div class="sbar-fill instant" style="width:{offer_percent}%"></div></div>'
            f'<span class="sbar-val" style="color:var(--ok)">{inr(offer)} &nbsp;·&nbsp; {tr("Instant UPI (<60s)", "तुरंत UPI (<60s)")}</span></div>'
            f'<div class="savings-note">⚡ <b>{tr("How savings are calculated:", "बचत की गणना:")}</b> {note}</div></div>')


def payout_card(receipt):
    return f"""
<div class="gpay-card">
  <div class="gpay-check-wrap">
    <svg class="gpay-check-svg" viewBox="0 0 52 52">
      <circle class="gpay-circle" cx="26" cy="26" r="24"/>
      <path class="gpay-check" d="M14.1 27.2l7.1 7.2 16.7-16.8"/>
    </svg>
  </div>
  <div class="gpay-status-badge">● {tr("INSTANT UPI SETTLEMENT SUCCESS", "त्वरित UPI निपटान सफल")}</div>
  <div class="gpay-amount">{inr(receipt['amt'])}</div>
  <div class="gpay-sub">{tr("Transferred to", "प्राप्तकर्ता:")} <b>{escape(receipt['to'])}</b></div>
  
  <div class="gpay-divider"></div>
  
  <div class="gpay-details-grid">
    <div class="gpay-col">
      <span class="gpay-label">{tr("TRANSACTION REF", "लेन-देन संदर्भ")}</span>
      <span class="gpay-val">{receipt['id']}</span>
    </div>
    <div class="gpay-col">
      <span class="gpay-label">{tr("SETTLEMENT SPEED", "निपटान गति")}</span>
      <span class="gpay-val" style="color:var(--ok)">⚡ {tr("42 Seconds", "42 सेकंड")}</span>
    </div>
    <div class="gpay-col">
      <span class="gpay-label">{tr("CLAIM FILE ID", "दावा संदर्भ")}</span>
      <span class="gpay-val">{st.session_state.get('cid', 'C1')}</span>
    </div>
    <div class="gpay-col">
      <span class="gpay-label">{tr("ADMIN SAVINGS", "प्रशासनिक बचत")}</span>
      <span class="gpay-val" style="color:var(--ok)">{inr(receipt['saved'])}</span>
    </div>
  </div>
  
  <div class="gpay-badge-footer">
    <span>🛡️ {tr("Designed around IRDAI Minor Motor Claims Workflow", "आईआरडीएआई मोटर दावा कार्यप्रवाह अनुरूप")}</span> &nbsp;·&nbsp; <span>{tr("Zero Workshop Downtime", "शून्य गैराज प्रतीक्षा")}</span>
  </div>
</div>
"""


def receipt_text(receipt):
    return f"""====================================================
           AUTO-SETTLE AI · CLAIMS SETTLEMENT RECEIPT
====================================================
Claim Reference    : {st.session_state.get('cid', 'C1')}
Transaction ID     : {receipt['id']}
Date & Time        : {receipt['ts']}
Beneficiary UPI    : {receipt['to']}
Payment Mode       : Instant UPI (Touchless STP)
Settlement Status  : SUCCESS / CREDITED (42s)
----------------------------------------------------
VALUATION & FINANCIAL BREAKDOWN
----------------------------------------------------
Gross Garage Repair   : {inr(receipt['garage'])}
Depreciation & Excess : Deducted as per policy terms
Insurer Savings       : {inr(receipt['saved'])}
----------------------------------------------------
FINAL CASH SETTLEMENT : {inr(receipt['amt'])}
====================================================
This is an electronically generated settlement voucher 
prototype designed around IRDAI minor motor claim workflows.
===================================================="""
