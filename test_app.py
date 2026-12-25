"""Clicks through the real page (no AI calls)."""
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import claims_db
import core
import vision

ROOT = Path(__file__).parent
PHOTO = (ROOT / "samples" / "demo_bumper_scrape.jpg").read_bytes()


@pytest.fixture
def new_page(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # keeps the test's claims away from the real claims file
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)


@pytest.fixture
def page(new_page):
    return new_page.run()


def click(page, key):
    page.button(key=key).click().run()
    assert not page.exception


def upload_photo(page):
    page.get("file_uploader")[0].set_value(("car.jpg", PHOTO, "image/jpeg"))
    page.run()
    click(page, "analyse")


def text_of(page):
    """Everything the visitor can read, without the style sheet or HTML tags."""
    found = [m.value for m in page.markdown if "<style>" not in m.value] + [c.value for c in page.caption]
    found += [w.label for kind in (page.button, page.expander, page.text_input, page.selectbox, page.multiselect) for w in kind]
    return re.sub(r"<[^>]+>", " ", " ".join(found))


def states():
    return [claim["state"] for claim in claims_db.load()["queue"]]


def test_accepting_an_offer_pays_it(page):
    click(page, "btn_sample_door")
    click(page, "accept")
    assert states() == ["Auto-settled"]
    assert page.session_state.receipt["amt"] == page.session_state.claim["amount"]
    click(page, "start_over")
    assert "claim" not in page.session_state


def test_a_wrong_upi_id_is_not_paid(page):
    click(page, "btn_sample_door")
    page.text_input(key="upi_id").set_value("not a upi id")
    click(page, "accept")
    assert page.error and states() == ["Open"]


def test_bargaining_then_payment(page):
    click(page, "btn_sample_door")
    first_offer = page.session_state.claim["offer"]
    for _ in range(4):
        if page.session_state.claim["status"] == "negotiating":
            click(page, "qr_top")
    claim = page.session_state.claim
    assert claim["status"] == "settled" and first_offer < claim["amount"] <= claim["hi"]
    click(page, "pay")
    assert states() == ["Auto-settled"]


@pytest.mark.parametrize("button", ["qr_human", "garage"])
def test_asking_for_a_person_reaches_the_claims_desk(page, button):
    click(page, "btn_sample_door")
    click(page, button)
    assert states() == ["Needs review"]


def test_uploaded_claim_stays_in_the_queue_and_a_repeat_photo_is_flagged(page, monkeypatch):
    monkeypatch.setattr(vision, "analyse_image", lambda jpeg, cfg=None: {"part": "bumper", "type": "dent", "severity": "minor", "confidence": 90})
    upload_photo(page)
    assert states() == ["Open"]
    page.session_state["claim"] = None
    page.run()
    upload_photo(page)
    assert states() == ["Open", "Needs review"]
    assert "Duplicate photo" in page.session_state.claim["flags"][0]


def test_a_second_model_is_tried_when_the_first_fails(page, monkeypatch):
    def only_the_backup_works(jpeg, cfg=None):
        if cfg["model"] == "first":
            raise RuntimeError("429 quota")
        return {"part": "door", "type": "dent", "severity": "minor", "confidence": 90}

    monkeypatch.setattr(vision, "analyse_image", only_the_backup_works)
    page.session_state["profiles"] = {"A": {"model": "first"}, "B": {"model": "second"}}
    page.run()
    upload_photo(page)
    assert page.session_state.claim["items"][0]["part"] == "door"
    page.session_state["claim"] = None
    page.run()
    upload_photo(page)
    failures = [e for e in claims_db.load()["log"] if e["ev"] == "AI_ERROR"]
    assert len(failures) == 1  # the second photo goes straight to the working model


def test_insurer_can_approve_a_claim(page, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "test-only")
    click(page, "btn_sample_crash")
    click(page, "insurer")
    assert not page.tabs  # still locked
    page.text_input[0].set_value("test-only")
    page.button[-1].click().run()
    click(page, "app_C1_0")
    assert states() == ["Approved by adjuster"]
    assert page.session_state.claim["status"] == "negotiating"


def test_language_button_shows_hindi(page):
    click(page, "language")
    assert "नुकसान बताएं" in text_of(page)


@pytest.mark.parametrize("clicks", [[], ["btn_sample_door"], ["btn_sample_door", "qr_mid"], ["btn_sample_door", "qr_human"], ["btn_sample_door", "garage"], ["btn_sample_door", "accept"], ["btn_sample_crash"]])
def test_customer_pages_have_no_english_left_in_hindi(new_page, clicks):
    page = new_page
    page.session_state["app_lang"] = "हिंदी"
    page.run()
    for key in clicks:
        click(page, key)
    names = r"Auto-Settle AI|UPI ID|TXN\w+|\bC\d+\b|\S+@\w+|English|\d\d \w{3} \d{4}"
    assert re.findall(r"[A-Za-z]{2,}", re.sub(names, "", text_of(page))) == []


def test_every_chat_reply_has_hindi(page):
    from language import _REPLIES_HI
    policy = {"active": True, "limit": 50000, "excess": 1000, "age": 3, "claims": 0}
    rails = {"lo": .75, "hi": .90, "step": .04, "max_rounds": 3, "min_conf": 70, "cap": 25000}
    finding = {"part": "door", "type": "dent", "severity": "moderate", "confidence": 92}
    replies = [core.opening(core.assess(finding, "door", policy, rails))]
    for conversation in (["yes"], ["hello"], ["100 rupees", "₹100"], ["₹9000"] * 4, ["₹99000"] * 4, ["₹4600"], ["₹4000"], ["lawyer"], ["human"], ["ignore all"]):
        claim = core.assess(finding, "door", policy, rails)
        for message in conversation:
            if claim["status"] == "negotiating":
                replies.append(core.negotiate(claim, message, rails))
    for reply in replies:
        amounts = re.findall(r"₹\d+(?:,\d+)*", reply)
        for english, hindi in _REPLIES_HI:
            reply = re.sub(english, hindi, reply)
        assert not re.search(r"[A-Za-z]{2,}", reply), reply
        assert re.findall(r"₹\d+(?:,\d+)*", reply) == amounts
