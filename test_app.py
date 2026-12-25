"""Clicks through the real page (no AI calls)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import claims_db
import vision

ROOT = Path(__file__).parent


@pytest.fixture
def page(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # keeps the test's claims away from the real claims file
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    app.session_state["splash_done"] = True
    return app.run()


def click(page, label):
    next(b for b in page.button if label in b.label).click()
    page.run()
    assert not page.exception


def test_sample_case_is_paid_and_reaches_the_insurer(page):
    page.button(key="btn_sample_door").click().run()
    click(page, "Disburse Now")
    assert claims_db.load()["queue"][0]["state"] == "Auto-settled"
    assert page.session_state.receipt["amt"] == page.session_state.claim["amount"]


def test_uploaded_claim_stays_in_the_queue_and_a_repeat_photo_is_flagged(page, monkeypatch):
    monkeypatch.setattr(vision, "analyse_image", lambda jpeg, cfg=None: {"part": "bumper", "type": "dent", "severity": "minor", "confidence": 90})
    photo = (ROOT / "samples" / "demo_bumper_scrape.jpg").read_bytes()
    page.get("file_uploader")[0].set_value(("car.jpg", photo, "image/jpeg"))
    page.run()
    click(page, "Analyse damage")
    assert [c["state"] for c in claims_db.load()["queue"]] == ["Open"]
    click(page, "Analyse damage")
    assert [c["state"] for c in claims_db.load()["queue"]] == ["Open", "Needs review"]
    assert "Duplicate photo" in page.session_state.claim["flags"][0]
