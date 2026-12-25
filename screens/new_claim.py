"""The "New claim" page: photo in, AI findings out, and a new claim started from them."""
import hashlib
import json
import os

import streamlit as st
from PIL import Image

import claims_db
import core
import vision
from language import tr
from photos import MAX_SIZE, photo_quality, to_jpeg
from sample_cases import SAMPLE_CASES
from screens.claim_result import show_claim
from screens.loading import car_loading

# (part, English label, Hindi label)
PART_OPTIONS = [
    ("auto", "🤖 Unsure · Let AI Auto-Detect (Recommended)", "🤖 निश्चित नहीं · AI द्वारा स्वतः पहचानें (अनुशंसित)"),
    ("bumper", "🚗 Front / Rear Bumper", "🚗 बम्पर (Bumper)"),
    ("door", "🚪 Side Door Panel", "🚪 दरवाज़ा (Door Panel)"),
    ("fender", "🛡️ Fender / Quarter Panel", "🛡️ फेंडर (Fender)"),
    ("headlight", "💡 Headlight / Fog Light", "💡 हेडलाइट (Headlight)"),
    ("bonnet", "🚘 Bonnet / Engine Hood", "🚘 बोनट (Hood)"),
    ("windshield", "🪟 Windshield / Glass", "🪟 विंडशील्ड (Windshield)"),
    ("mirror", "🪞 Side View Mirror", "🪞 साइड मिरर (Mirror)"),
    ("taillight", "🚨 Taillight / Brake Light", "🚨 बैक लाइट (Taillight)"),
    ("boot", "📦 Boot / Trunk Lid", "📦 डिक्की (Trunk)"),
    ("grille", "🏁 Front Grille", "🏁 ग्रिल (Grille)"),
    ("wheel", "🛞 Wheel Rim / Alloy", "🛞 पहिया रिम (Wheel)"),
]
PART_LABELS = {part: (english, hindi) for part, english, hindi in PART_OPTIONS}


def show(settings):
    left, right = st.columns([1, 1.1], gap="large")
    with left, st.container(border=True):
        st.markdown(f"#### {tr('① Capture the damage', '① क्षति की फोटो अपलोड करें')}")
        upload, claimed, analyse = _upload_form()
        _sample_case_buttons(settings, upload)
        _manual_entry(settings, claimed)
    with right, st.container(border=True):
        st.markdown(f"#### {tr('Your photo', 'आपकी फोटो')}")
        _show_photo(upload)

    if analyse and upload:
        _analyse_upload(settings, upload, claimed)
    if st.session_state.get("claim"):
        st.divider()
        show_claim(st.session_state.claim, settings)


def _upload_form():
    upload = st.file_uploader(tr("Photo or short video of the damage", "क्षति की फोटो या छोटा वीडियो"), type=["jpg", "jpeg", "png", "webp", "mp4", "mov"])
    claimed = st.selectbox(
        tr("Which part is damaged?", "कौन सा हिस्सा क्षतिग्रस्त है?"),
        list(PART_LABELS),
        format_func=lambda part: tr(*PART_LABELS[part]),
        index=0,
    )
    if claimed == "auto":
        st.caption(tr("✨ **Smart Auto-Detect Active:** Unsure about vehicle panel names? The AI vision model will automatically inspect and identify all damaged parts directly from your photo.",
                      "✨ **स्मार्ट डिटेक्शन सक्रिय:** वाहन के पुर्जों को लेकर अनिश्चित हैं? एआई मॉडल आपकी फोटो से सभी क्षतिग्रस्त भागों की स्वतः पहचान करेगा।"))
    analyse = st.button(tr("Analyse damage", "क्षति का विश्लेषण करें"), type="primary", disabled=upload is None)
    return upload, claimed, analyse


def _sample_case_buttons(settings, upload):
    nothing_started = not st.session_state.get("claim") and not upload
    with st.expander(tr("⚡ Pre-filled sample cases (Instant 1-Click Demo)", "⚡ पूर्व-भरे नमूना केस (तुरंत 1-क्लिक डेमो)"), expanded=nothing_started):
        st.caption(tr("Works 100% offline with bundled photos — 1-click end-to-end demo flow.", "ऑफ़लाइन तस्वीरों के साथ तुरंत काम करता है — बिना एपीआई 1-क्लिक डेमो।"))
        for column, (key, case) in zip(st.columns(len(SAMPLE_CASES)), SAMPLE_CASES.items()):
            with column:
                if os.path.exists(case["path"]):
                    st.image(case["path"], width="stretch")
                title = tr(case["title"], case["title_hi"]).split(":", 1)[-1].strip()  # without the "Demo 1:" prefix
                st.markdown(f"<div style='font-size:0.80rem;font-weight:700;margin:3px 0 1px;line-height:1.2'>{title}</div>", unsafe_allow_html=True)
                st.caption(tr(case["desc"], case["desc_hi"]))
                if st.button(tr("Run Demo", "डेमो चलाएं"), key="btn_" + key, type="secondary", width="stretch"):
                    _start_sample_case(settings, key, case)


def _start_sample_case(settings, key, case):
    photo = Image.open(case["path"]).convert("RGB")
    photo.thumbnail(MAX_SIZE)
    st.session_state.img = (photo, case["finding"].get("box"))
    st.session_state.sample_active = case["path"]
    st.session_state.active_sample_key = key
    _start_claim(settings, case["finding"], case["claimed"])
    st.rerun()


def _manual_entry(settings, claimed):
    with st.expander(tr("AI unavailable? Enter findings manually", "एआई अनुपलब्ध? मैन्युअल रूप से विवरण दर्ज करें")):
        parts = st.multiselect(tr("Damaged parts", "क्षतिग्रस्त भाग"), list(core.PARTS), ["bumper"])
        damage = st.selectbox(tr("Damage type", "क्षति का प्रकार"), list(core.TYP))
        severity = st.selectbox(tr("Severity", "तीव्रता"), list(core.SEV))
        confidence = st.slider(tr("Confidence %", "सटीकता %"), 0, 100, 85)
        photo_clear = st.checkbox(tr("Photo is clear", "फोटो स्पष्ट है"), True)
        if not st.button(tr("Use manual findings", "मैन्युअल विवरण उपयोग करें")) or not parts:
            return
        finding = {
            "part": parts[0], "type": damage, "severity": severity, "confidence": confidence, "quality_ok": photo_clear,
            "items": [{"part": part, "type": damage, "severity": severity} for part in parts],
            "notes": "Manually entered findings",
        }
        st.session_state.active_sample_key = None
        st.session_state.pop("img", None)
        _start_claim(settings, finding, claimed)
        st.rerun()


def _show_photo(upload):
    sample = st.session_state.get("sample_active")
    if upload is not None and upload.type.startswith("video"):
        st.video(upload)
    elif upload is not None:
        st.image(upload, width=470)
        _show_photo_quality(photo_quality(upload.getvalue()))
    elif sample and os.path.exists(sample):
        st.image(sample, width=470)
        st.markdown(f'<span class="pill ok">⚡ {tr("Verified Sample Photo Loaded", "सत्यापित नमूना फोटो लोड की गई")}</span>', unsafe_allow_html=True)
    else:
        st.info(tr("Your photo will appear here once you upload it or load a sample case.", "फोटो अपलोड करने या नमूना केस लोड करने पर वह यहाँ दिखाई देगी।"))


def _show_photo_quality(quality):
    if quality is None:
        return
    if quality >= 75:
        level, text = "ok", f"🟢 Photo quality: Verified & clear ({quality}%)"
    elif quality >= 50:
        level, text = "warn", f"🟡 Photo quality: Acceptable ({quality}%)"
    else:
        level, text = "bad", f"🔴 Blurry / low quality ({quality}%). Consider retaking"
    st.markdown(f'<span class="pill {level}">{text}</span><div class="lbl" style="margin-top:4px">Measured from sharpness and exposure</div>', unsafe_allow_html=True)


def _analyse_upload(settings, upload, claimed):
    try:
        with car_loading("Analysing your photo. This usually takes 10 to 20 seconds..."):
            photo, jpeg = to_jpeg(upload.getvalue(), upload.type.startswith("video"))
            fingerprint = hashlib.sha256(jpeg).hexdigest()
            flags = ["Duplicate photo: this image was already submitted"] if claims_db.is_known_photo(fingerprint) else []
            finding = vision.analyse_image(jpeg, settings.model)
            claims_db.log("AI_VISION", json.dumps(finding))
        st.session_state.img = (photo, finding.get("box"))
        st.session_state.sample_active = None
        st.session_state.active_sample_key = None
        _start_claim(settings, finding, claimed, flags)
        claims_db.remember_photo(fingerprint)
        st.rerun()
    except Exception as e:
        st.error(friendly_error(e) + " You can also try another photo, or use the manual option.")
        claims_db.log("AI_ERROR", str(e))
        with st.expander("Technical details"):
            st.code(str(e))


def _start_claim(settings, finding, claimed, flags=()):
    """Price the damage, open the chat with an offer (or escalate), and queue the claim for the insurer."""
    claim = core.assess(finding, claimed, settings.policy, settings.rails, flags)
    st.session_state.claim = claim
    st.session_state.chat = []
    st.session_state.receipt = None
    st.session_state.balloons_shown = False
    claims_db.log("ESTIMATE", f"net={core.inr(claim['net'])} range={core.inr(claim['lo'])}-{core.inr(claim['hi'])} risk={claim['risk']}")
    if claim["status"] == "escalated":
        claims_db.log("DECISION", "ESCALATED: " + "; ".join(claim["flags"]))
    else:
        st.session_state.chat.append(("assistant", core.opening(claim)))
        claims_db.log("OFFER", f"opening {core.inr(claim['offer'])}")
    st.session_state.cid = claims_db.add_claim(claim, st.session_state.get("active_sample_key"))


def friendly_error(error):
    """Turn a raw exception into a one-line reason the user can act on."""
    text = str(error).lower()

    def mentions(*words):
        return any(word in text for word in words)

    if mentions("json", "expecting", "delimiter"):
        return "The AI's reply could not be read (it may have been cut off)."
    if mentions("api key", "api_key", "authentication", "unauthorized", "401", "403", "permission", "invalid x-api-key"):
        return "The AI service rejected the request. Check your API key in Streamlit Secrets."
    if mentions("keyerror", "'key'"):
        return "Missing 'key' in your model Secrets configuration."
    if mentions("no available providers", "503"):
        return "No provider is currently online for this free model on OpenRouter. Try switching to Gemini or Groq."
    if mentions("429", "quota", "rate limit", "resource_exhausted", "overloaded"):
        return "The AI service is busy or out of quota. Wait a minute and try again."
    if mentions("404") or mentions("model") and mentions("not found", "does not exist"):
        return "The AI model name was not found. Check the model name in the app's Secrets."
    if mentions("timed out", "timeout", "connection", "name resolution"):
        return "Could not reach the AI service. Check the connection and try again."
    if mentions("video", "cv2", "opencv"):
        return "Could not read that video. Try a photo instead."
    return "We could not analyse that photo."
