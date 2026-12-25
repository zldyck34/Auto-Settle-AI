"""Saves claims, the audit log and photo fingerprints in one JSON file.

Every visitor of a running app shares this file; it is meant for demos, not real customers.
"""
import json
import os
import time

DB = "claims_db.json"


def empty():
    return {"queue": [], "log": [], "hashes": []}


def load():
    try:
        with open(DB, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return empty()


def save(db):
    """Write to a second file first, so a crash cannot leave half a database."""
    try:
        with open(DB + ".tmp", "w", encoding="utf-8") as f:
            json.dump(db, f, indent=1)
        os.replace(DB + ".tmp", DB)
    except Exception:
        try:
            with open(DB, "w", encoding="utf-8") as f:
                json.dump(db, f, indent=1)
        except Exception:
            pass


def log(event, detail):
    db = load()
    db["log"].append({"t": time.strftime("%H:%M:%S"), "ev": event, "detail": detail})
    save(db)


def add_claim(claim, sample_key):
    """Put a new claim in the adjuster's queue and return its id."""
    db = load()
    claim_id = f"C{len(db['queue']) + 1}"
    escalated = claim["status"] == "escalated"
    db["queue"].append({
        "id": claim_id,
        "state": "Needs review" if escalated else "Open",
        "detail": "ESCALATED: " + "; ".join(claim["flags"]) if escalated else "Negotiating",
        "net": claim["net"],
        "gross": claim["gross"],
        "paid": 0,
        "claimed": claim["claimed"],
        "sample_key": sample_key,
    })
    save(db)
    return claim_id


def update_claim(claim_id, **changes):
    db = load()
    entry = next((x for x in db["queue"] if x["id"] == claim_id), None)
    if entry:
        entry.update(changes)
        save(db)


def is_known_photo(fingerprint):
    return fingerprint in load()["hashes"]


def remember_photo(fingerprint):
    db = load()
    if fingerprint not in db["hashes"]:
        db["hashes"].append(fingerprint)
        save(db)
