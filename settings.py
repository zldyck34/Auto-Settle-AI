"""Default rules, the AI models set in secrets, and the admin password."""
import os
from dataclasses import dataclass, field

import streamlit as st

import vision
from language import tr

DEFAULT_RAILS = {"lo": .75, "hi": .90, "step": .04, "max_rounds": 3, "min_conf": 70, "cap": 25000}
DEFAULT_POLICY = {"active": True, "limit": 50000, "excess": 1000, "age": 3, "claims": 0}
ENV_PROFILE = "Default (from secrets)"


@dataclass
class Settings:
    """What the claim screens need to know. The insurer can change all of it in admin mode."""

    model: dict | None  # None means the model set through environment variables
    rails: dict
    policy: dict
    is_admin: bool = False
    backup_models: list = field(default_factory=list)  # tried in order if the first model fails


def _configured_models():
    return {name: profile for name, profile in st.session_state.profiles.items() if profile is not None}


def customer_settings():
    """Default rules and the AI model the customer picked, or the first one. The other models are backups."""
    models = _configured_models()
    chosen = models.pop(st.session_state.get("customer_model"), None) or (models.pop(next(iter(models))) if models else None)
    return Settings(chosen, DEFAULT_RAILS, DEFAULT_POLICY, backup_models=list(models.values()))


def choose_model():
    """Let the customer pick the AI model, if there is more than one."""
    names = list(_configured_models())
    if len(names) > 1:
        st.selectbox(tr("AI model", "एआई मॉडल"), names, key="customer_model")


def admin_password():
    try:
        password = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:  # no secrets file
        password = ""
    return password or os.getenv("ADMIN_PASSWORD", "")


def load_model_profiles():
    """Put the available AI models in st.session_state.profiles, once per visit."""
    if "profiles" in st.session_state:
        return
    profiles = {ENV_PROFILE: None, **_ai_secret(), **_models_secret()}
    env_model_usable = vision.default_model().get("key") or os.getenv("PROVIDER") == "ollama"
    if len(profiles) > 1 and not env_model_usable:
        del profiles[ENV_PROFILE]
    st.session_state.profiles = profiles


def _ai_secret():
    """The [ai] table: type, model_name, base_url, api_key."""
    try:
        ai = dict(st.secrets["ai"])
    except Exception:
        return {}
    return {"Default (from [ai] secret)": {
        "type": model_type(ai.get("type", "openai")),
        "model": ai.get("model_name") or ai.get("model", ""),
        "base_url": ai.get("base_url", ""),
        "key": ai.get("api_key") or ai.get("key", ""),
    }}


def _models_secret():
    """One [models.<name>] table per extra model."""
    profiles = {}
    try:
        for name, table in dict(st.secrets.get("models", {})).items():
            profile = dict(table)
            profile["type"] = model_type(profile.get("type", "openai"))
            profile["key"] = profile.get("key") or profile.get("api_key", "")
            profiles[name] = profile
    except Exception:
        pass
    return profiles


def model_type(name):
    return "openai" if name == "openai-compatible" else name
