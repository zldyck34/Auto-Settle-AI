"""Runs several AI models on the same photo and scores them."""
import time

import streamlit as st

import core
import vision
from photos import to_jpeg


def show():
    st.markdown("### Compare AI models on the same photo")
    st.caption("Add models in the Rules and AI models tab, upload a test photo, tick the parts that are truly damaged, and run. Repeat with several photos for averages.")
    profiles = st.session_state.profiles
    upload = st.file_uploader("Test photo", type=["jpg", "jpeg", "png", "webp"], key="cmpu")
    damaged_parts = st.multiselect("Parts that are truly damaged (enables accuracy scores)", list(core.PARTS))
    models = st.multiselect("Models to compare", list(profiles), default=list(profiles)[:1])
    results = st.session_state.setdefault("cmp", [])

    if st.button("Run comparison", disabled=not (upload and models)):
        _, jpeg = to_jpeg(upload.getvalue(), False)
        for name in models:
            results.append({"Photo": upload.name, "Model": name, **_test_model(profiles[name], jpeg, damaged_parts)})
    if results:
        _show_results(results)


def _test_model(profile, jpeg, damaged_parts):
    started = time.time()
    try:
        finding = vision.analyse_image(jpeg, profile)
        seconds = round(time.time() - started, 1)
        found = sorted({i.get("part") for i in (finding.get("items") or [finding])})
        row = {
            "Time (s)": seconds,
            "Parts found": ", ".join(map(str, found)),
            "Worst severity": finding.get("severity"),
            "Self-reported confidence": finding.get("confidence"),
        }
        if damaged_parts:
            row["Precision"], row["Recall"] = vision.score(found, damaged_parts)
        return row
    except Exception as e:
        return {"Time (s)": round(time.time() - started, 1), "Parts found": "ERROR: " + str(e)[:150]}


def _show_results(results):
    import pandas as pd

    table = pd.DataFrame(results)
    st.dataframe(table, width="stretch")
    if "Recall" in table:
        st.write("**Average per model** (higher recall = misses fewer parts; higher precision = invents fewer):")
        averages = table.dropna(subset=["Recall"]).groupby("Model")[["Precision", "Recall", "Time (s)"]].mean().round(2)
        st.dataframe(averages, width="stretch")
    if st.button("Clear comparison results"):
        st.session_state.cmp = []
        st.rerun()
