"""How the app works and what it assumes."""
import streamlit as st

from language import tr


def show():
    st.markdown(tr("""
1. **You send a photo** or short video of the damage.
2. **AI describes the damage:** which parts, what kind, and how bad.
3. **Fixed rules set the price.** The AI never decides an amount, so an offer can't go outside the approved range.
4. **You accept and get paid,** or a person takes over if anything is unclear.
""", """
1. **आप नुकसान की फोटो** या छोटा वीडियो भेजते हैं।
2. **एआई नुकसान बताता है:** कौन से हिस्से, किस तरह का और कितना।
3. **कीमत तय नियमों से निकलती है।** एआई कभी राशि तय नहीं करता, इसलिए प्रस्ताव तय सीमा से बाहर नहीं जा सकता।
4. **आप स्वीकार करके भुगतान पाते हैं,** या कुछ अस्पष्ट हो तो कोई व्यक्ति जाँच करता है।
"""))
    st.markdown("**" + tr("What this demo assumes", "इस डेमो की मान्यताएं") + "**")
    st.markdown(tr("""
- No real money moves. Payments are simulated.
- Prices come from a sample parts and labour table, with labour at ₹500 per hour.
- Parts lose 5% of their value for each year of the car's age, up to 50%. The share your policy asks you to pay is then taken off.
- Cash offers stay between 75% and 90% of the claim value unless the insurer changes this.
- A person checks the claim if the photo is unclear or already used, the AI is unsure, the damage is severe, the amount is too high, the part doesn't match, the policy isn't active, or there are repeat claims.
- The photo quality score measures sharpness and brightness. It does not detect fraud.
- We have not measured how accurately the AI spots damage.
""", """
- असली पैसा नहीं भेजा जाता। भुगतान केवल दिखाने के लिए है।
- कीमतें पुर्जों और मज़दूरी की एक नमूना सूची से हैं, मज़दूरी ₹500 प्रति घंटा।
- कार की उम्र के हर साल पुर्जों की कीमत 5% घटती है, अधिकतम 50%। फिर पॉलिसी में आपका हिस्सा घटाया जाता है।
- नकद प्रस्ताव दावे के मूल्य के 75% से 90% के बीच रहता है, जब तक बीमाकर्ता इसे न बदले।
- कोई व्यक्ति तब जाँच करता है जब फोटो साफ़ न हो या पहले इस्तेमाल हुई हो, एआई निश्चित न हो, नुकसान गंभीर हो, राशि बहुत अधिक हो, हिस्सा मेल न खाए, पॉलिसी चालू न हो, या बार-बार दावे हुए हों।
- फोटो की गुणवत्ता केवल साफ़ी और रोशनी से मापी जाती है। यह धोखाधड़ी नहीं पकड़ती।
- एआई नुकसान कितनी सटीकता से पहचानता है, यह मापा नहीं गया है।
"""))
