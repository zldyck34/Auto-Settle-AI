"""Three demo claims with ready-made AI findings, so the demo works without an API key or internet."""
import os

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "samples")

SAMPLE_CASES = {
    "sample_bumper": {
        "title": "Bumper scrape",
        "title_hi": "बम्पर पर खरोंच",
        "desc": "A small job with a quick offer",
        "desc_hi": "छोटा नुकसान, तुरंत प्रस्ताव",
        "path": os.path.join(SAMPLE_DIR, "demo_bumper_scrape.jpg"),
        "claimed": "bumper",
        "finding": {
            "part": "bumper", "type": "scratch", "severity": "minor", "confidence": 94, "quality_ok": True,
            "items": [{"part": "bumper", "type": "scratch", "severity": "minor", "box": [0.20, 0.45, 0.55, 0.45]}],
            "box": [0.20, 0.45, 0.55, 0.45],
            "notes": "Localized paint scratch and plastic scuff on front bumper corner without structural cracks."
        }
    },
    "sample_door": {
        "title": "Door dent",
        "title_hi": "दरवाज़े पर डेंट",
        "desc": "A bigger repair, with room to bargain",
        "desc_hi": "बड़ी मरम्मत, मोलभाव की गुंजाइश",
        "path": os.path.join(SAMPLE_DIR, "demo_door_dent.jpg"),
        "claimed": "door",
        "finding": {
            "part": "door", "type": "dent", "severity": "moderate", "confidence": 92, "quality_ok": True,
            "items": [
                {"part": "door", "type": "dent", "severity": "moderate", "box": [0.18, 0.22, 0.65, 0.60]},
                {"part": "door", "type": "scratch", "severity": "minor", "box": [0.30, 0.40, 0.38, 0.28]}
            ],
            "box": [0.18, 0.22, 0.65, 0.60],
            "notes": "Sheet-metal body crease across lower passenger door panel with clear-coat abrasion."
        }
    },
    "sample_crash": {
        "title": "Front crash",
        "title_hi": "सामने की टक्कर",
        "desc": "Too serious for the app, so a person checks it",
        "desc_hi": "गंभीर नुकसान, जाँच कोई व्यक्ति करेगा",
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
            "notes": "Multi-component impact damage with fractured bumper assembly and shattered polycarbonate headlight lens."
        }
    }
}
