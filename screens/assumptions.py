"""The "Assumptions" page: how the app works and what it assumes."""
import streamlit as st

STEPS = {
    "1. Capture": "Send a photo or short video and name the damaged part.",
    "2. Assess": "An AI model describes the damage: parts, type and severity.",
    "3. Price": "Fixed rules turn that into a repair cost and a cash offer you can negotiate.",
    "4. Decide": "Accept and get paid, or a human adjuster takes over if anything is unclear.",
}
ASSUMPTIONS = """
- Costs come from a mock parts and labour table with illustrative rupee values and a labour rate of ₹500 per hour.
- Parts lose 5% of value per year of vehicle age, up to 50%; the policy excess is deducted from the claim.
- The cash settlement band is 75% to 90% of the net claim value, editable by the insurer.
- Escalation triggers: unusable photo, low AI confidence, severe damage, over-cap or over-limit claims, wrong part claimed, duplicate photo submission (SHA-256 fingerprinting), lapsed policy, repeat claims, rule-changing or angry chat messages.
- Payments are simulated. Photo quality is a measured sharpness and exposure check, not a fraud test.
- Accuracy of the damage detection has not been measured on a labelled set."""


def show():
    st.markdown("#### How it works")
    for column, (title, text) in zip(st.columns(len(STEPS)), STEPS.items()):
        column.markdown(f'<div class="card"><div class="val">{title}</div><div>{text}</div></div>', unsafe_allow_html=True)
    st.markdown("**The AI describes; fixed code decides.** The AI never sets an amount, so an offer can never go outside the approved range. Every step is logged.")
    st.markdown("#### Assumptions")
    st.markdown(ASSUMPTIONS)
