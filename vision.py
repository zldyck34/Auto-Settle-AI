"""Asks an AI model about a damage photo and reads its reply.

Works with Claude, any OpenAI-compatible API (OpenAI, Gemini, Groq, OpenRouter) or a local Ollama model.
"""
import base64
import json
import os
import re
import time

import requests

from core import PARTS, damaged_items, valid_box

MAX_TOKENS = 2500  # generous: thinking models spend part of this budget before answering
BUSY_WORDS = ("429", "quota", "rate limit", "rate_limit", "exhausted", "overloaded", "busy")
REQUEST_SECONDS = 60  # longest wait for one reply; a model's "timeout" setting overrides it

VISION_PROMPT = ("You are a careful motor-insurance vehicle damage inspector. Examine the WHOLE image systematically, area by area (front bumper, grille, bonnet, both fenders, headlights, doors, mirrors, windshield, wheels and tyres, rear). List EVERY visibly damaged, torn or missing part in items, including partly visible ones, and do not stop at the most obvious damage. Return ONLY JSON: "
  '{"part": one of %s, "type": one of dent|scratch|crack|broken, "severity": one of minor|moderate|severe, '
  '"items": [{"part","type","severity","box": [x,y,width,height] fractions 0-1 tightly around THAT part} for EVERY damaged part], "confidence": 0-100 integer, '
  '"quality_ok": false if blurry, dark, cropped or not a vehicle, "box": [x,y,width,height] fractions 0-1 around the worst damage, '
  '"notes": one short sentence}. The top-level part/type/severity describe the worst damage.') % "|".join(PARTS)

SECOND_LOOK_PROMPT = ("Earlier you listed these damaged parts: %s. Look at the image again, area by area. "
                      'Return ONLY JSON {"items":[every damaged part including any you missed, each {"part","type","severity","box":[x,y,width,height] fractions 0-1 tightly around that part}]}. Allowed parts: ' + "|".join(PARTS))


# Talking to the models


def default_model():
    """The model set through environment variables, used when none is set in the app's secrets."""
    provider = os.getenv("PROVIDER", "anthropic")
    if provider == "openai":
        return {
            "type": "openai",
            "model": os.getenv("OPENAI_MODEL", ""),
            "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            "key": os.getenv("OPENAI_API_KEY", ""),
        }
    if provider == "ollama":
        return {
            "type": "ollama",
            "model": os.getenv("OLLAMA_MODEL", "qwen2.5vl:7b"),
            "base_url": os.getenv("OLLAMA_URL", "http://localhost:11434"),
            "key": "",
        }
    return {
        "type": "anthropic",
        "model": os.getenv("MODEL", "claude-sonnet-5-5"),
        "base_url": "",
        "key": os.getenv("ANTHROPIC_API_KEY", ""),
    }


def ask_llm(prompt, img_jpeg=None, cfg=None):
    """Send a prompt, with an optional photo, and return the reply text."""
    cfg = cfg or default_model()
    photo = base64.b64encode(img_jpeg).decode() if img_jpeg else None
    if cfg["type"] == "ollama":
        return _ask_ollama(prompt, photo, cfg)
    if cfg["type"] in ("openai", "openai-compatible"):
        return _ask_openai(prompt, photo, cfg)
    return _ask_anthropic(prompt, photo, cfg)


def _ask_ollama(prompt, photo, cfg):
    message = {"role": "user", "content": prompt}
    if photo:
        message["images"] = [photo]
    base_url = (cfg.get("base_url") or "http://localhost:11434").rstrip("/").removesuffix("/api/chat")
    r = requests.post(base_url + "/api/chat", timeout=300,
                      json={"model": cfg["model"], "messages": [message], "stream": False})
    r.raise_for_status()
    return r.json()["message"]["content"]


def _ask_openai(prompt, photo, cfg):
    from openai import OpenAI

    content = [{"type": "text", "text": prompt}]
    if photo:
        content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + photo}})
    base_url = (cfg.get("base_url") or "https://api.openai.com/v1").rstrip("/")
    headers = None
    if "openrouter" in base_url.lower():
        headers = {"HTTP-Referer": "https://auto-settle-ng434.streamlit.app", "X-Title": "Auto-Settle AI"}
    client = OpenAI(api_key=cfg.get("key") or cfg.get("api_key") or "", base_url=base_url,
                    default_headers=headers, timeout=cfg.get("timeout", REQUEST_SECONDS), max_retries=0)  # retries are handled below

    request = {"model": cfg["model"], "messages": [{"role": "user", "content": content}], "max_tokens": MAX_TOKENS}
    if "gemini" in str(cfg.get("model", "")).lower():
        request["reasoning_effort"] = "low"  # cuts the thinking time a lot
    attempts = 3
    if cfg.get("timeout"):
        attempts = 2  # another model is waiting to take over
    for attempt in range(attempts):
        try:
            return client.chat.completions.create(**request).choices[0].message.content
        except Exception as e:
            error = str(e).lower()
            if attempt == attempts - 1:
                raise
            if "reasoning_effort" in error:  # this model does not support the setting
                request.pop("reasoning_effort", None)
                continue
            if not any(word in error for word in BUSY_WORDS):
                raise
            time.sleep(3 * (attempt + 1))


def _ask_anthropic(prompt, photo, cfg):
    import anthropic

    content = []
    if photo:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": photo}})
    content.append({"type": "text", "text": prompt})
    r = anthropic.Anthropic(api_key=cfg.get("key") or None, timeout=cfg.get("timeout", REQUEST_SECONDS), max_retries=1).messages.create(
        model=cfg["model"], max_tokens=MAX_TOKENS, messages=[{"role": "user", "content": content}])
    return r.content[0].text


# Reading the reply


def _parse_json(text):
    """Find the JSON object in a reply that may also contain chat, code fences or small JSON mistakes."""
    if not text:
        raise ValueError("Empty model response")
    for candidate in _json_candidates(text):
        no_trailing_commas = re.sub(r",\s*([}\]])", r"\1", candidate)
        double_quoted = no_trailing_commas.replace("'", '"')
        quoted_keys = re.sub(r'(?<=\{|,)\s*(\w+)\s*:', r' "\1":', double_quoted)
        for attempt in (candidate, no_trailing_commas, quoted_keys):
            try:
                return json.loads(attempt)
            except Exception:
                pass
    raise ValueError("No JSON object found in model response: " + str(text[:150]))


def _json_candidates(text):
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        yield fenced.group(1)
    balanced = _first_balanced_object(text)
    if balanced:
        yield balanced
    widest = re.search(r"\{.*\}", text, re.S)
    if widest:
        yield widest.group(0)


def _first_balanced_object(text):
    """The text from the first { to the } that closes it."""
    start = text.find("{")
    depth = 0
    for i in range(max(start, 0), len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def analyse_image(jpeg, cfg=None):
    """Ask the model to describe the damage, then ask it to look again for anything it missed."""
    try:
        finding = _parse_json(ask_llm(VISION_PROMPT, jpeg, cfg))
    except ValueError:  # empty, cut-off or non-JSON reply: ask once more, strictly
        finding = _parse_json(ask_llm(VISION_PROMPT + " IMPORTANT: reply with ONE compact JSON object only. No markdown, no commentary.", jpeg, cfg))
    try:
        time.sleep(1.5)  # brief pause to stay under burst rate limits
        _look_again(finding, jpeg, cfg)
    except Exception:
        pass  # the first answer is still usable
    return finding


def _look_again(finding, jpeg, cfg):
    """Replace the finding's parts with a second list, if that one is at least as long."""
    first = damaged_items(finding)
    reply = _parse_json(ask_llm(SECOND_LOOK_PROMPT % json.dumps(first), jpeg, cfg))
    second = damaged_items(reply) if reply.get("items") else []
    known_parts = {i.get("part") for i in first}
    if not second or len(second) < len(known_parts):
        return

    finding["added"] = len({i.get("part") for i in second} - known_parts)
    for item in second:
        if not valid_box(item.get("box")):
            _reuse_first_box(item, first, finding)
    finding["items"] = second


def _reuse_first_box(item, first, finding):
    for earlier in [*first, finding]:
        if earlier.get("part") == item.get("part") and valid_box(earlier.get("box")):
            item["box"] = earlier["box"]
            return


def score(found, truth):
    """Precision and recall of the damaged parts a model found versus the true parts."""
    found, truth = set(found), set(truth)
    correct = len(found & truth)
    precision = round(correct / len(found), 2) if found else 0.0
    recall = round(correct / len(truth), 2) if truth else 0.0
    return precision, recall
