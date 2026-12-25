"""Tests for reading AI replies (no real AI calls)."""
import io
import json

import pytest
from PIL import Image

import vision


def _jpeg():
    b = io.BytesIO(); Image.new("RGB", (64, 64)).save(b, "JPEG"); return b.getvalue()


def _good(**kw):
    return json.dumps({"part": "bumper", "type": "dent", "severity": "minor", "confidence": 90, "quality_ok": True,
                       "items": [{"part": "bumper", "type": "dent", "severity": "minor"}], **kw})


@pytest.mark.parametrize("bad_first", ["", '{"part": "bumper", "items": [{"part": "bum', "I cannot help with that"])
def test_analyse_image_retries_once_on_empty_or_truncated_reply(monkeypatch, bad_first):
    replies = iter([bad_first, _good(), _good()])          # 1st vision call bad, retry good, 2nd-pass good
    monkeypatch.setattr(vision, "ask_llm", lambda prompt, img=None, cfg=None: next(replies))
    f = vision.analyse_image(_jpeg())
    assert f["items"][0]["part"] == "bumper"


def test_analyse_image_gives_up_after_one_retry(monkeypatch):
    monkeypatch.setattr(vision, "ask_llm", lambda prompt, img=None, cfg=None: "")
    with pytest.raises(ValueError): vision.analyse_image(_jpeg())


def test_score_precision_recall():
    assert vision.score(["bumper", "door"], ["bumper", "fender"]) == (0.5, 0.5)


def test_token_budget_is_generous():
    assert vision.MAX_TOKENS >= 2000


def test_a_hanging_model_is_given_up_on_after_one_wait():
    """The openai library retries by itself unless told not to, which tripled every wait."""
    import socket
    import time

    import openai  # noqa: F401  loading it takes a while and must not count as waiting

    with socket.create_server(("127.0.0.1", 0)) as silent:  # accepts the request but never answers
        address = f"http://127.0.0.1:{silent.getsockname()[1]}/v1"
        started = time.time()
        with pytest.raises(Exception, match="timed out"):
            vision.ask_llm("hello", cfg={"type": "openai", "model": "x", "key": "x", "base_url": address, "timeout": 1})
    assert time.time() - started < 2.9
