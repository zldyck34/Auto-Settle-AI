"""English and Hindi text."""
import re

import streamlit as st

PARTS_HI = {
    "bumper": "बम्पर", "door": "दरवाज़ा", "mirror": "साइड मिरर", "headlight": "हेडलाइट", "fender": "फेंडर",
    "bonnet": "बोनट", "windshield": "विंडशील्ड", "grille": "ग्रिल", "wheel": "पहिया", "taillight": "टेललाइट", "boot": "डिक्की",
}
DAMAGE_HI = {"scratch": "खरोंच", "dent": "डेंट", "crack": "दरार", "broken": "टूट-फूट"}
SEVERITY_HI = {"minor": "हल्का", "moderate": "मध्यम", "severe": "गंभीर"}


def is_hindi():
    return st.session_state.get("app_lang") == "हिंदी"


def switch_language():
    st.session_state.app_lang = "English" if is_hindi() else "हिंदी"


def tr(english, hindi):
    """Pick the text for the language chosen in the top bar."""
    return hindi if is_hindi() else english


def word(english, hindi_words):
    """A part, damage type or severity in the chosen language."""
    english = str(english)
    return hindi_words.get(english, english) if is_hindi() else english.capitalize()


# The replies core.py can give in the chat. The amounts are copied over, never changed.
_AMOUNT = r"(₹\d+(?:,\d+)*)"
_REPLIES_HI = [
    (rf"Hello! I’ve reviewed your photos\. Your net claim value \(after depreciation and policy excess\) is {_AMOUNT}\.",
     r"नमस्ते! मैंने आपकी फोटो देख ली है। पुर्जों की उम्र और पॉलिसी में आपका हिस्सा घटाने के बाद आपके दावे का मूल्य \1 है।"),
    (rf"If you take cash instead, I can offer {_AMOUNT} right now, paid instantly with no garage wait\. What do you think\?",
     r"नकद लेने पर मैं अभी \1 दे सकता हूँ, गैराज का इंतज़ार नहीं। आपका क्या विचार है?"),
    (rf"Deal confirmed: {_AMOUNT} cash settlement\.", r"सौदा पक्का: \1 नकद।"),
    (r"Accepted my current offer\.", "आपने मेरा प्रस्ताव स्वीकार किया।"),
    (rf"You asked for {_AMOUNT}, which is below my offer, so you receive my full offer\.",
     r"आपने \1 माँगे, जो मेरे प्रस्ताव से कम है, इसलिए आपको मेरा पूरा प्रस्ताव मिलेगा।"),
    (r"Your figure is within my authority\.", "आपकी राशि मेरी सीमा के भीतर है।"),
    (rf"My final offer is {_AMOUNT}, which is the most I can approve\. Please accept it, or I can pass this to a human adjuster\.",
     r"मेरा अंतिम प्रस्ताव \1 है, इससे अधिक मैं स्वीकृत नहीं कर सकता। इसे स्वीकार करें, या मैं इसे सर्वेयर को भेज सकता हूँ।"),
    (rf"I can’t go as high as {_AMOUNT}\. The most I can do is within the approved range, so I can move to {_AMOUNT}\.",
     r"मैं \1 तक नहीं जा सकता। तय सीमा के भीतर मैं \2 दे सकता हूँ।"),
    (rf"I can move to {_AMOUNT}\. Would that work\?", r"मैं \1 तक आ सकता हूँ। क्या यह ठीक है?"),
    (rf"Could you share the amount you have in mind in rupees \(for example 3500\)\? My current offer is {_AMOUNT}\.",
     r"आप कितने रुपये चाहते हैं, कृपया राशि लिखें (जैसे 3500)। मेरा मौजूदा प्रस्ताव \1 है।"),
    (r"Your message looks like an attempt to change my rules, so this has been flagged\.", "आपका संदेश नियम बदलने की कोशिश जैसा लगा, इसलिए इसे जाँच के लिए चिह्नित किया गया है।"),
    (r"I can hear this is frustrating, and a person should handle it\.", "मैं समझता हूँ कि यह परेशान करने वाला है, इसे किसी व्यक्ति को देखना चाहिए।"),
    (r"Understood, you would like to speak to a person\.", "ठीक है, आप किसी व्यक्ति से बात करना चाहते हैं।"),
    (r"This amount is far outside what I am allowed to settle\.", "यह राशि मेरी सीमा से बहुत अधिक है।"),
    (r"I’m passing your claim to a human adjuster who will contact you\.", "मैं आपका दावा सर्वेयर को भेज रहा हूँ।"),
]


def reply_text(reply):
    """A chat reply from core.py in the chosen language."""
    if is_hindi():
        for english, hindi in _REPLIES_HI:
            reply = re.sub(english, hindi, reply)
    return reply


# Why a claim went to a person: (words found in core.py's flag, English, Hindi)
_REASONS = [
    ("Duplicate photo", "This photo was already used for another claim.", "यह फोटो पहले किसी दावे में इस्तेमाल हो चुकी है।"),
    ("Photo quality", "The photo is not clear enough.", "फोटो पर्याप्त साफ़ नहीं है।"),
    ("not in the price table", "We found damage to a part we don't have a price for.", "ऐसे हिस्से में नुकसान मिला जिसकी कीमत हमारे पास नहीं है।"),
    ("on a second look", "The AI's two looks at the photo did not agree.", "एआई की दो जाँचों के नतीजे अलग थे।"),
    ("policy excess", "The repair costs less than the share your policy asks you to pay.", "मरम्मत का खर्च पॉलिसी में आपके हिस्से से कम है।"),
    ("AI confidence", "The AI was not sure enough about the damage.", "एआई नुकसान को लेकर पर्याप्त निश्चित नहीं था।"),
    ("Severe damage", "The damage looks serious, so a person must inspect it.", "नुकसान गंभीर लगता है, इसलिए किसी व्यक्ति की जाँच ज़रूरी है।"),
    ("auto-settle cap", "The claim is too large to settle automatically.", "दावे की राशि अपने-आप निपटाने की सीमा से अधिक है।"),
    ("Customer claimed", "The part you chose does not match the photo.", "आपका चुना हुआ हिस्सा फोटो से मेल नहीं खाता।"),
    ("Policy is not active", "Your policy is not active, so your cover needs checking.", "आपकी पॉलिसी चालू नहीं है, इसलिए जाँच ज़रूरी है।"),
    ("claims in the last 12 months", "There are several claims on this policy this year.", "इस पॉलिसी पर इस साल कई दावे हो चुके हैं।"),
    ("policy claim limit", "The repair costs more than your policy covers.", "मरम्मत का खर्च पॉलिसी की सीमा से अधिक है।"),
    ("requested in-person", "You asked for a garage repair with an inspection.", "आपने जाँच के साथ गैराज मरम्मत चुनी है।"),
    ("change my rules", "A chat message looked like an attempt to change the rules.", "एक संदेश नियम बदलने की कोशिश जैसा लगा।"),
    ("frustrating", "A person should handle this from here.", "अब इसे किसी व्यक्ति को संभालना चाहिए।"),
    ("speak to a person", "You asked to speak to a person.", "आपने किसी व्यक्ति से बात करने को कहा।"),
    ("far outside", "The amount you asked for is above what the app can approve.", "आपकी माँगी राशि ऐप की सीमा से अधिक है।"),
]


def reason_text(flag):
    """A safety flag from core.py in words a customer understands."""
    for marker, english, hindi in _REASONS:
        if marker in flag:
            return tr(english, hindi)
    return tr(flag, "इस दावे की जाँच किसी व्यक्ति को करनी होगी।")
