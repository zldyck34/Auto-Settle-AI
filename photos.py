"""Prepares uploaded photos and draws the damage boxes on them."""
import io
import os
import tempfile

import streamlit as st
from PIL import Image, ImageDraw, ImageFont

import core

MAX_SIZE = (800, 800)
SEVERITY_COLOURS = {"minor": "#22A55A", "moderate": "#F59E0B", "severe": "#EF4444"}
DEFAULT_COLOUR = "#EB6F46"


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


def draw_damage_boxes(image, items, fallback_box=None):
    """Draw a labelled box per damaged part, coloured by severity. Returns (image, number of boxes)."""
    image = image.copy()
    draw = ImageDraw.Draw(image)
    font = _font(max(16, image.width // 34))
    line_width = max(3, image.width // 260)

    boxed = [i for i in items if core.valid_box(i.get("box"))]
    for item in boxed:
        left, top, right, bottom = _to_pixels(item["box"], image.size)
        colour = SEVERITY_COLOURS.get(item.get("severity"), DEFAULT_COLOUR)
        draw.rectangle([left, top, right, bottom], outline=colour, width=line_width)
        text_colour = "#1A1A1A" if item.get("severity") == "moderate" else "white"
        _draw_label(draw, str(item["part"]).title(), left, top, colour, text_colour, font)

    if not boxed and core.valid_box(fallback_box):  # the AI gave one box for the whole photo
        draw.rectangle(_to_pixels(fallback_box, image.size), outline=DEFAULT_COLOUR, width=line_width + 1)
    return image, len(boxed)


def _to_pixels(box, size):
    x, y, w, h = box
    width, height = size
    return [x * width, y * height, min(width - 1, (x + w) * width), min(height - 1, (y + h) * height)]


def _draw_label(draw, text, left, box_top, colour, text_colour, font):
    pad = 4
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    label_height = b - t + 2 * pad
    top = box_top - label_height if box_top - label_height >= 0 else box_top  # inside the box if there is no room above
    draw.rectangle([left, top, left + r - l + 2 * pad, top + label_height], fill=colour)
    draw.text((left + pad - l, top + pad - t), text, fill=text_colour, font=font)


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()
