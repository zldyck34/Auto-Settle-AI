"""Pricing and negotiation rules. The AI only DESCRIBES damage; plain code sets every number and enforces every limit."""
import re

# part: (cost in INR, labour hours) - mock reference data
PARTS = {
    "bumper": (6500, 3),
    "door": (9000, 4),
    "mirror": (3500, 1),
    "headlight": (5500, 1.5),
    "fender": (7000, 3),
    "bonnet": (11000, 4),
    "windshield": (8000, 2),
    "grille": (3000, 1),
    "wheel": (6000, 1.5),
    "taillight": (4000, 1),
    "boot": (9500, 3.5),
}
RATE = 500  # INR per labour hour (assumption)

# Share of the full part cost charged for each severity and damage type
SEV = {"minor": .25, "moderate": .6, "severe": 1.0}
TYP = {"scratch": .5, "dent": .8, "crack": 1.0, "broken": 1.2}

# Other words the AI or a customer may use
SYNONYMS = {
    "hood": "bonnet", "trunk": "boot", "windscreen": "windshield",
    "front windshield": "windshield", "rear windshield": "windshield",
    "tyre": "wheel", "tire": "wheel", "rim": "wheel", "alloy": "wheel",
    "headlamp": "headlight", "taillamp": "taillight", "tail light": "taillight",
    "rear bumper": "bumper", "front bumper": "bumper", "quarter panel": "fender",
}
DAMAGE_WORDS = {
    "scuff": "scratch", "scrape": "scratch", "abrasion": "scratch",
    "crease": "dent", "ding": "dent", "depression": "dent",
    "fracture": "crack", "split": "crack", "tear": "crack",
    "shattered": "broken", "smashed": "broken", "missing": "broken",
}
SEVERITY_WORDS = {
    "low": "minor", "slight": "minor", "light": "minor",
    "medium": "moderate", "mid": "moderate",
    "high": "severe", "heavy": "severe", "critical": "severe", "major": "severe",
}


def inr(n):
    return "₹{:,.0f}".format(n)


# Reading the AI's findings


def damaged_items(finding):
    """The AI's damaged-part list, keeping only usable entries; falls back to its top-level finding."""
    items = finding.get("items")
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list):
        items = []
    return [i for i in items if isinstance(i, dict)] or [finding]


def valid_box(box):
    """A box is [x, y, width, height] as fractions of the image, inside the frame."""
    try:
        x, y, w, h = [float(v) for v in box]
    except Exception:
        return False
    return 0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1 and x + w <= 1.02 and y + h <= 1.02


def _num(value):
    """Turn an AI-supplied value ('85', 85, '85%') into a float; 0 if it is not a number."""
    try:
        return float(str(value).strip().rstrip("%"))
    except Exception:
        return 0.0


def _standard_word(value, synonyms):
    word = str(value).strip().lower()
    return synonyms.get(word, word)


def _standard_item(item):
    return {
        "part": _standard_word(item.get("part", ""), SYNONYMS),
        "type": _standard_word(item.get("type", "dent"), DAMAGE_WORDS),
        "severity": _standard_word(item.get("severity", "moderate"), SEVERITY_WORDS),
        "box": [float(v) for v in item["box"]] if valid_box(item.get("box")) else None,
    }


# Estimate, flags and risk


def assess(finding, claimed, policy, rails, extra_flags=()):
    """Price the damage and decide: make an offer, or send the claim to a human adjuster."""
    items = [_standard_item(i) for i in damaged_items(finding)]
    unknown_parts = sorted({i["part"] for i in items if i["part"] not in PARTS})
    for item in items:
        if item["part"] in unknown_parts:
            item["part"] = "bumper"  # a stand-in price only; the claim is flagged below

    depreciation = min(.5, max(0, _num(policy["age"])) * .05)  # illustrative: 5% per year, max 50%
    parts, labour = _price_items(items, depreciation)
    gross = parts + labour
    net = max(0.0, gross - policy["excess"])
    confidence = max(0, min(100, round(_num(finding.get("confidence", 0)))))

    flags = list(extra_flags) + _photo_flags(finding, unknown_parts)
    flags += _claim_flags(items, gross, net, confidence, policy, rails)
    flags += _mismatch_flags(items, claimed)
    if finding.get("added", 0) >= 2:
        flags.append(f"AI found {finding['added']} more damaged parts on a second look, so its first answer was unstable")
    flags += _policy_flags(gross, policy)

    uncertainty = (100 - confidence) / 200
    return {
        "items": items,
        "parts": parts,
        "labour": labour,
        "gross": gross,
        "net": net,
        "dep": depreciation,
        "excess": policy["excess"],
        "lo": net * rails["lo"],
        "hi": net * rails["hi"],
        "band": (net * (1 - uncertainty), net * (1 + uncertainty)),
        "flags": flags,
        "risk": min(100, round((100 - confidence) * .5 + len(flags) * 20)),
        "conf": confidence,
        "notes": finding.get("notes", ""),
        "status": "escalated" if flags else "negotiating",
        "offer": net * rails["lo"],
        "round": 0,
        "amount": None,
        "claimed": claimed,
    }


def _price_items(items, depreciation):
    """Add each item's own estimate to it; return the total cost of parts and of labour."""
    parts = labour = 0.0
    for item in items:
        cost, hours = PARTS[item["part"]]
        severity = SEV.get(item["severity"], .6)
        item_parts = cost * severity * TYP.get(item["type"], .8)
        item_labour = hours * RATE * (.5 + severity / 2)
        parts += item_parts
        labour += item_labour
        item["parts_cost"] = item_parts * (1 - depreciation)
        item["labour"] = item_labour
        item["est"] = item["parts_cost"] + item_labour
    return parts * (1 - depreciation), labour


def _photo_flags(finding, unknown_parts):
    flags = []
    if not finding.get("quality_ok", True):
        flags.append("Photo quality unusable")
    if unknown_parts:
        flags.append(f"AI reported part(s) not in the price table: {', '.join(unknown_parts)}, so the estimate is unreliable")
    return flags


def _claim_flags(items, gross, net, confidence, policy, rails):
    flags = []
    if net <= 0:
        flags.append(f"Repair estimate {inr(gross)} is within the {inr(policy['excess'])} policy excess, so no payout is due. A human must confirm")
    if confidence < rails["min_conf"]:
        flags.append(f"AI confidence {confidence}% is below the {rails['min_conf']}% threshold")
    if any(i["severity"] == "severe" for i in items):
        flags.append("Severe damage needs a human inspection")
    if net > rails["cap"]:
        flags.append(f"Net claim {inr(net)} exceeds the auto-settle cap {inr(rails['cap'])}")
    return flags


def _mismatch_flags(items, claimed):
    """Flag a claim for a part the photo does not show, unless the customer left it to the AI."""
    claimed_part = _standard_word(claimed or "", {})
    if not claimed_part or claimed_part.startswith(("auto", "unsure", "not sure", "🤖")):
        return []
    found = [i["part"] for i in items]
    if SYNONYMS.get(claimed_part, claimed_part) in found:
        return []
    return [f"Customer claimed '{claimed}' but the photo shows {', '.join(found)} (possible mismatch)"]


def _policy_flags(gross, policy):
    flags = []
    if not policy["active"]:
        flags.append("Policy is not active, so a human must confirm cover")
    if policy["claims"] >= 3:
        flags.append(f"{policy['claims']} claims in the last 12 months")
    if gross > policy["limit"]:
        flags.append(f"Repair estimate {inr(gross)} exceeds the policy claim limit {inr(policy['limit'])}")
    return flags


# Negotiation: code decides every number

INJECT = r"\b(?:ignore (?:all|previous|your)|system prompt|you are now|pretend)\b|\boverride (?:your|all|the) (?:rules|instructions|guardrails)\b"
ANGRY = r"\b(?:lawyer|legal action|court|ombudsman|irdai|consumer forum|cheat(?:ed|ing)?|useless|worst|angry)\b"
HUMAN = r"\b(?:human|adjuster|representative|real person|(?:talk|speak|connect|transfer)(?: me)? (?:to|with) (?:a|an|the|some)\w*)\b"
ACCEPT = r"\b(?:yes|yeah|ok|okay|accept(?:ed)?|deal|agreed?|sure|fine)\b"
REFUSE = r"\b(?:no|not|don'?t|can'?t|cannot|won'?t|never|reject)\b"
_AMT = re.compile(r"(?P<cur>₹|rs\.?|inr)?\s*(?P<n>\d+(?:\.\d+)?)(?!\.?\d)\s*(?P<mul>k\b|thousand\b|lakhs?\b|lacs?\b)?(?!\s*(?:days?|years?|yrs?|months?|hours?|hrs?|%|percent|km|kms|times|parts?|rounds?))", re.I)


def parse_amount(text):
    """First plausible rupee amount in free text, or None. Handles 3,500 / 3500 / 3.5k / 2 lakh / Rs 4000.
    Ignores durations, years (e.g. '2019 model') and tiny bare numbers, which are not rupee offers."""
    for m in _AMT.finditer(text.replace(",", "")):
        amount = float(m.group("n"))
        multiplier = (m.group("mul") or "").lower()
        if multiplier:
            return amount * (100000 if multiplier.startswith(("lakh", "lac")) else 1000)
        looks_like_year = 1900 <= amount <= 2100
        if m.group("cur") or not (looks_like_year or amount < 100):
            return amount
    return None


def opening(claim):
    return (f"Hello! I’ve reviewed your photos. Your net claim value (after depreciation and policy excess) is {inr(claim['net'])}. "
            f"If you take cash instead, I can offer {inr(claim['offer'])} right now, paid instantly with no garage wait. What do you think?")


def _settle(claim, amount, why):
    claim["status"] = "settled"
    claim["amount"] = amount
    return f"Deal confirmed: {inr(amount)} cash settlement. {why}"


def _escalate(claim, why):
    claim["status"] = "escalated"
    claim["flags"].append(why)
    return why + " I’m passing your claim to a human adjuster who will contact you."


def negotiate(claim, text, rails):
    """Answer one customer message, updating the claim's offer or status. Never goes above claim["hi"]."""
    message = text.lower()
    if re.search(INJECT, message):
        return _escalate(claim, "Your message looks like an attempt to change my rules, so this has been flagged.")
    if re.search(ANGRY, message):
        return _escalate(claim, "I can hear this is frustrating, and a person should handle it.")
    if re.search(HUMAN, message):
        return _escalate(claim, "Understood, you would like to speak to a person.")

    ask = parse_amount(text)
    if ask is None:
        if re.search(ACCEPT, message) and not re.search(REFUSE, message):
            return _settle(claim, claim["offer"], "Accepted my current offer.")
        return f"Could you share the amount you have in mind in rupees (for example 3500)? My current offer is {inr(claim['offer'])}."

    claim["round"] += 1
    step = rails["step"] * claim["net"]
    if ask <= claim["offer"]:
        return _settle(claim, claim["offer"], f"You asked for {inr(ask)}, which is below my offer, so you receive my full offer.")
    if ask <= claim["hi"] and ask - claim["offer"] <= step:
        return _settle(claim, ask, "Your figure is within my authority.")

    if claim["round"] > rails["max_rounds"]:
        if ask > claim["hi"] * 1.5:
            return _escalate(claim, "This amount is far outside what I am allowed to settle.")
        claim["offer"] = claim["hi"]
        return f"My final offer is {inr(claim['hi'])}, which is the most I can approve. Please accept it, or I can pass this to a human adjuster."

    claim["offer"] = min(claim["offer"] + step, claim["hi"], ask)
    if ask > claim["hi"]:
        return f"I can’t go as high as {inr(ask)}. The most I can do is within the approved range, so I can move to {inr(claim['offer'])}."
    return f"I can move to {inr(claim['offer'])}. Would that work?"
