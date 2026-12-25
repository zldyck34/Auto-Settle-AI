"""Three demo claims with ready-made AI findings, so the demo works without an API key or internet."""
import os

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "samples")
SEVERE_CRASH_PHOTO = os.path.join(SAMPLE_DIR, "demo_severe_crash.jpg")

SAMPLE_CASES = {
    "sample_bumper": {
        "title": "⚡ Demo 1: Bumper Corner Scrape (Instant STP Payout)",
        "title_hi": "⚡ डेमो 1: बम्पर स्क्रैच (त्वरित नकद भुगतान)",
        "desc": "Real parking scrape on bumper corner. Automated touchless payout (~₹471 instant offer).",
        "desc_hi": "पार्किंग पिलर से लगा बम्पर स्क्रैच। तुरंत स्वचालित भुगतान (~₹471 तुरंत प्रस्ताव)।",
        "path": os.path.join(SAMPLE_DIR, "demo_bumper_scrape.jpg"),
        "claimed": "bumper",
        "finding": {
            "part": "bumper", "type": "scratch", "severity": "minor", "confidence": 94, "quality_ok": True,
            "items": [{"part": "bumper", "type": "scratch", "severity": "minor", "box": [0.20, 0.45, 0.55, 0.45]}],
            "box": [0.20, 0.45, 0.55, 0.45],
            "notes": "Verified photo: localized paint scratch and plastic scuff on front bumper corner without structural cracks."
        }
    },
    "sample_door": {
        "title": "⚡ Demo 2: Door Panel Deep Crease (Moderate Multi-Part Valuation)",
        "title_hi": "⚡ डेमो 2: दरवाज़े पर डेंट व खरोंच (विस्तृत मूल्यांकन)",
        "desc": "Pronounced impact dent on side door. Instant offer ~₹4,859 (up to ₹5,830 approval ceiling).",
        "desc_hi": "साइड डोर पर गहरा डेंट एवं रंग खरोंच। तुरंत प्रस्ताव ~₹4,859 (अधिकतम ₹5,830 सीमा)।",
        "path": os.path.join(SAMPLE_DIR, "demo_door_dent.jpg"),
        "claimed": "door",
        "finding": {
            "part": "door", "type": "dent", "severity": "moderate", "confidence": 92, "quality_ok": True,
            "items": [
                {"part": "door", "type": "dent", "severity": "moderate", "box": [0.18, 0.22, 0.65, 0.60]},
                {"part": "door", "type": "scratch", "severity": "minor", "box": [0.30, 0.40, 0.38, 0.28]}
            ],
            "box": [0.18, 0.22, 0.65, 0.60],
            "notes": "Verified photo: sheet-metal body crease across lower passenger door panel with clear-coat abrasion."
        }
    },
    "sample_crash": {
        "title": "🚨 Demo 3: Severe Front Collision (Safety Guardrail Escalation)",
        "title_hi": "🚨 डेमो 3: गंभीर दुर्घटना क्षति (सर्वेयर समीक्षा अनिवार्य)",
        "desc": "Fractured bumper, shattered headlight, and deformed fender. Triggers adjuster inspection.",
        "desc_hi": "टूटा बम्पर, फूटी हेडलाइट व मुड़ा फेंडर। सुरक्षा नियमों द्वारा तत्काल सर्वेयर को भेजा गया।",
        "path": os.path.join(SAMPLE_DIR, "demo_severe_crash.jpg"),
        "claimed": "bumper",
        "finding": {
            "part": "bumper", "type": "broken", "severity": "severe", "confidence": 96, "quality_ok": True,
            "items": [
                {"part": "bumper", "type": "broken", "severity": "severe", "box": [0.15, 0.40, 0.70, 0.50]},
                {"part": "headlight", "type": "broken", "severity": "severe", "box": [0.55, 0.20, 0.35, 0.32]},
                {"part": "fender", "type": "dent", "severity": "moderate", "box": [0.65, 0.30, 0.30, 0.45]}
            ],
            "box": [0.15, 0.40, 0.70, 0.50],
            "notes": "Verified photo: multi-component impact damage with fractured bumper assembly and shattered polycarbonate headlight lens."
        }
    }
}
