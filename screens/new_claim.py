"""A claim from photo to payment. Shows one step at a time: photo, offer, paid."""
import hashlib
import json
import time

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

import claims_db
import core
import vision
from language import DAMAGE_HI, PARTS_HI, SEVERITY_HI, is_hindi, tr, word
from photos import MAX_SIZE, photo_quality, to_jpeg
from sample_cases import SAMPLE_CASES
from screens import my_claims, offer, payment, review
from screens.loading import checking_photo
from screens.photo_view import file_url, image_url
from settings import choose_model

SECONDS_BEFORE_NEXT_MODEL = 25
_last_failure = {}  # AI model name: when it last failed, shared by all visitors

UPLOAD_BOX_HINDI = """<style>
[data-testid="stFileUploaderDropzone"] button p,[data-testid="stFileUploaderDropzoneInstructions"] span{font-size:0}
[data-testid="stFileUploaderDropzone"] button p::after{content:"फ़ाइल चुनें";font-size:1rem}
[data-testid="stFileUploaderDropzoneInstructions"] span:last-of-type::after{content:"फोटो या वीडियो, अधिकतम 200 MB";font-size:.9rem}
</style>"""


def show(settings):
    my_claims.sync()
    claim = st.session_state.get("claim")
    status = claim["status"] if claim else None
    _show_progress(status)
    _scroll_up_on_new_step(status)
    if claim is None:
        _show_photo_step(settings)
    elif status == "negotiating":
        offer.show(claim, settings)
    elif status == "settled":
        payment.show(claim, settings)
    else:
        review.show(claim, settings)


def _show_progress(status):
    middle = tr("Person checks", "व्यक्ति द्वारा जाँच") if status in ("escalated", "rejected") else tr("Offer", "प्रस्ताव")
    steps = [tr("Photo", "फोटो"), middle, tr("Paid", "भुगतान")]
    if status is None:
        current = 0
    elif status == "settled":
        current = 3 if st.session_state.get("receipt") else 2
    else:
        current = 1
    cells = ""
    for i, name in enumerate(steps):
        state = "done" if i < current else "now" if i == current else ""
        cells += f'<li class="{state}"{" aria-current=step" if i == current else ""}>{name}</li>'
    st.markdown(f'<ol class="steps">{cells}</ol>', unsafe_allow_html=True)


def _scroll_up_on_new_step(status):
    """Each step replaces the last one, so without this a phone would stay scrolled halfway down."""
    holder = st.container(key="scroll_up")  # always present, so the panels below keep their open or closed state
    if st.session_state.get("last_step") == status:
        return
    st.session_state.last_step = status
    with holder:
        components.html(f"<!-- {status} --><script>const main = window.parent.document.querySelector('[data-testid=\"stMain\"]'); if (main) main.scrollTop = 0;</script>", height=0)  # the comment makes the browser run it again for each step


# The photo step


def _show_photo_step(settings):
    with st.container(key="hero"):
        picture, form = st.columns([1.1, 1], gap="large", vertical_alignment="center")
        cover = st.empty()
        with form, st.container(key="upload"):
            upload = _show_upload(settings, cover)
        with picture:
            _show_picture(upload)
    with st.container(key="examples"):
        st.markdown("### " + tr("Try an example", "कोई उदाहरण आज़माएं"))
        _show_examples(settings)
    _show_manual_entry(settings)


def _show_upload(settings, cover):
    if is_hindi():  # Streamlit has no setting for the text inside the upload box
        st.markdown(UPLOAD_BOX_HINDI, unsafe_allow_html=True)
    upload = st.file_uploader(tr("Photo or short video of the damage", "नुकसान की फोटो या छोटा वीडियो"), type=["jpg", "jpeg", "png", "webp", "mp4", "mov"])
    if upload is None:
        return None
    if not upload.type.startswith("video"):
        _show_photo_quality(photo_quality(upload.getvalue()))
    names = {"auto": tr("Find it for me", "आप ही पहचानें"), **_labels(core.PARTS, PARTS_HI)}
    part = st.selectbox(tr("Which part is damaged?", "कौन सा हिस्सा खराब हुआ है?"), list(names), format_func=names.get)
    if not settings.is_admin:
        choose_model()
    if st.button(tr("Get my offer", "मेरा प्रस्ताव दिखाएं"), type="primary", width="stretch", key="analyse"):
        _analyse_upload(settings, upload, part, cover)
    return upload


def _show_picture(upload):
    """The headline, replaced by the visitor's own photo once there is one."""
    if upload is None:
        st.markdown(f'''<div class="headline"><h1>{tr("Show the damage. See your offer.", "नुकसान दिखाइए। प्रस्ताव देखिए।")}</h1>
<p>{tr("One clear photo is enough. If we are unsure, a person checks it.", "एक साफ़ फोटो काफ़ी है। संदेह हो तो कोई व्यक्ति जाँच करेगा।")}</p></div>''', unsafe_allow_html=True)
    elif upload.type.startswith("video"):
        st.video(upload)
    else:
        st.image(upload, width="stretch")


def _labels(words, hindi_words):
    return {w: word(w, hindi_words) for w in words}


def _show_photo_quality(quality):
    if quality is None:
        return
    if quality >= 75:
        level, text = "good", tr("Clear photo", "फोटो साफ़ है") + f" ({quality}%)"
    elif quality >= 50:
        level, text = "wait", tr("Usable photo. A sharper one may give a better result.", "फोटो चल जाएगी। ज़्यादा साफ़ फोटो से बेहतर नतीजा मिल सकता है।") + f" ({quality}%)"
    else:
        level, text = "stop", tr("This photo looks blurry or too dark. Try taking it again.", "फोटो धुंधली या अंधेरी लगती है। दोबारा लेकर देखें।") + f" ({quality}%)"
    st.markdown(f'<p class="note {level}">{text}</p>', unsafe_allow_html=True)
    st.caption(tr("Measured from sharpness and brightness.", "साफ़ी और रोशनी से मापा गया।"))


def _show_examples(settings):
    for column, (key, case) in zip(st.columns(len(SAMPLE_CASES)), SAMPLE_CASES.items()):
        with column, st.container(key="example_" + key):
            st.markdown(f'<div class="example"><img src="{file_url(case["path"])}" alt=""></div>', unsafe_allow_html=True)
            started = st.button(tr(case["title"], case["title_hi"]), key="btn_" + key, width="stretch")
            st.caption(tr(case["desc"], case["desc_hi"]))
            if started:
                _start_sample_case(settings, key, case)


def _start_sample_case(settings, key, case):
    photo = Image.open(case["path"]).convert("RGB")
    photo.thumbnail(MAX_SIZE)
    st.session_state.img = (photo, case["finding"].get("box"))
    st.session_state.active_sample_key = key
    _start_claim(settings, case["finding"], case["claimed"])
    st.rerun()


def _show_manual_entry(settings):
    with st.expander(tr("No photo? Describe the damage", "फोटो नहीं है? नुकसान बताएं")):
        parts = st.multiselect(tr("Damaged parts", "खराब हिस्से"), list(core.PARTS), ["bumper"], format_func=_labels(core.PARTS, PARTS_HI).get)
        damage = st.selectbox(tr("Kind of damage", "किस तरह का नुकसान"), list(core.TYP), format_func=_labels(core.TYP, DAMAGE_HI).get)
        severity = st.selectbox(tr("How bad is it?", "कितना नुकसान है?"), list(core.SEV), format_func=_labels(core.SEV, SEVERITY_HI).get)
        confidence, photo_clear = 85, True
        if settings.is_admin:  # lets the insurer try out the safety checks
            confidence = st.slider("AI confidence to simulate (%)", 0, 100, 85)
            photo_clear = st.checkbox("Photo is clear", True)
        if not st.button(tr("Get an offer from this", "इससे प्रस्ताव पाएं"), key="manual", disabled=not parts, width="stretch"):
            return
        finding = {
            "part": parts[0], "type": damage, "severity": severity, "confidence": confidence, "quality_ok": photo_clear,
            "items": [{"part": part, "type": damage, "severity": severity} for part in parts],
            "notes": "Manually entered findings",
        }
        st.session_state.active_sample_key = None
        st.session_state.pop("img", None)
        _start_claim(settings, finding, "auto")
        st.rerun()


def _analyse_upload(settings, upload, claimed, cover):
    started = time.time()
    try:
        photo, jpeg = to_jpeg(upload.getvalue(), upload.type.startswith("video"))
        with checking_photo(cover, tr("Checking your photo", "आपकी फोटो की जाँच हो रही है"),
                            tr("The AI looks for damage twice, then fixed rules set the price. This usually takes 10 to 20 seconds.", "एआई दो बार नुकसान खोजता है, फिर तय नियमों से कीमत निकलती है। इसमें आमतौर पर 10 से 20 सेकंड लगते हैं।"),
                            image_url(photo)):
            fingerprint = hashlib.sha256(jpeg).hexdigest()
            flags = ["Duplicate photo: this image was already submitted"] if claims_db.is_known_photo(fingerprint) else []
            finding = _describe_damage(jpeg, settings)
            claims_db.log("AI_VISION", json.dumps(finding))
        st.session_state.img = (photo, finding.get("box"))
        st.session_state.active_sample_key = None
        _start_claim(settings, finding, claimed, flags, started)
        claims_db.remember_photo(fingerprint)
        st.rerun()
    except Exception as e:
        claims_db.log("AI_ERROR", str(e))
        if settings.is_admin:
            st.error(friendly_error(e))
            st.code(str(e))
        else:
            st.error(tr("We couldn't check this photo just now. Try again in a minute, use another photo, or describe the damage in words.",
                        "अभी यह फोटो जाँची नहीं जा सकी। एक मिनट बाद फिर कोशिश करें, दूसरी फोटो डालें, या नीचे नुकसान बताएं।"))


def _describe_damage(jpeg, settings):
    """Ask the chosen AI model; if it fails or is too slow, ask the backup models in turn."""
    models = [settings.model, *settings.backup_models]
    models.sort(key=_failed_recently)  # keeps the order, but moves models that just failed to the end
    for model in models[:-1]:
        try:
            return _ask(jpeg, {**model, "timeout": SECONDS_BEFORE_NEXT_MODEL})
        except Exception as e:
            _last_failure[_name(model)] = time.time()
            claims_db.log("AI_ERROR", f"{_name(model)} failed, trying the next model: {e}")
    return _ask(jpeg, models[-1])


def _ask(jpeg, model):
    started = time.time()
    finding = vision.analyse_image(jpeg, model)
    claims_db.log("AI_TIME", f"{_name(model)} answered in {time.time() - started:.0f} seconds")
    return finding


def _name(model):
    return model["model"] if model else "Default model"


def _failed_recently(model):
    return time.time() - _last_failure.get(_name(model), 0) < 600


def _start_claim(settings, finding, claimed, flags=(), started=None):
    """Price the damage, open the chat with an offer (or escalate), and queue the claim for the insurer."""
    claim = core.assess(finding, claimed, settings.policy, settings.rails, flags)
    claim["started"] = started or time.time()
    st.session_state.claim = claim
    st.session_state.chat = []
    st.session_state.receipt = None
    claims_db.log("ESTIMATE", f"net={core.inr(claim['net'])} range={core.inr(claim['lo'])}-{core.inr(claim['hi'])} risk={claim['risk']}")
    if claim["status"] == "escalated":
        claims_db.log("DECISION", "ESCALATED: " + "; ".join(claim["flags"]))
    else:
        st.session_state.chat.append(("assistant", core.opening(claim)))
        claims_db.log("OFFER", f"opening {core.inr(claim['offer'])}")
    st.session_state.cid, st.session_state.code = claims_db.add_claim(claim, st.session_state.get("active_sample_key"))
    my_claims.remember(st.session_state.code)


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
