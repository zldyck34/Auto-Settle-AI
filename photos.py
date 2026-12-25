"""Prepares uploaded photos and scores their quality."""
import io
import os
import tempfile

import streamlit as st
from PIL import Image

MAX_SIZE = (800, 800)


def to_jpeg(raw, is_video):
    """Return (image, jpeg bytes) of an uploaded photo, or of the middle frame of a video."""
    image = _middle_frame(raw) if is_video else Image.open(io.BytesIO(raw)).convert("RGB")
    image.thumbnail(MAX_SIZE)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=80)
    return image, buffer.getvalue()


def _middle_frame(raw):
    import cv2

    file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    try:
        file.write(raw)
        file.close()
        video = cv2.VideoCapture(file.name)
        video.set(cv2.CAP_PROP_POS_FRAMES, video.get(cv2.CAP_PROP_FRAME_COUNT) // 2)
        ok, frame = video.read()
        video.release()
        if not ok:
            raise ValueError("Could not read the video")
        return Image.fromarray(frame[:, :, ::-1])  # OpenCV gives BGR
    finally:
        try:
            os.unlink(file.name)
        except Exception:
            pass


@st.cache_data(show_spinner=False)
def photo_quality(raw):
    """Score 0-100 from sharpness (how strong the edges are) and exposure (average brightness)."""
    try:
        import numpy as np

        image = Image.open(io.BytesIO(raw)).convert("L")
        image.thumbnail((640, 640))
        g = np.asarray(image, dtype="float64")
        edges = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
        sharpness = min(100.0, float(edges.var()) / 1.5)
        brightness = float(g.mean())
        if 55 <= brightness <= 205:
            exposure = 100.0
        else:
            exposure = max(0.0, 100 - min(abs(brightness - 55), abs(brightness - 205)) * 2)
        return round(0.75 * sharpness + 0.25 * exposure)
    except Exception:
        return None
