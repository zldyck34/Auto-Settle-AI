"""The car photo with each damaged part framed and labelled."""
import base64
import io
from functools import lru_cache
from html import escape

from PIL import Image

import core
from core import inr
from language import DAMAGE_HI, PARTS_HI, word

LABEL_HEIGHT = .1  # roughly, as a share of the photo's height


@lru_cache(maxsize=16)
def file_url(path):
    """A sample photo as a data URL, small enough for a thumbnail or the main photo."""
    with Image.open(path) as photo:
        return image_url(photo.convert("RGB"))


def image_url(photo):
    buffer = io.BytesIO()
    photo.save(buffer, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def damage_photo(photo, items, fallback_box=None, show_prices=True):
    """HTML for the photo. Boxes are placed in percent, so they fit any screen width."""
    boxed = [i for i in items if core.valid_box(i.get("box"))]
    if not boxed and core.valid_box(fallback_box):  # the AI gave one box for the whole photo
        boxed = [{"box": fallback_box, "severity": "moderate"}]
    frames = labels = ""
    used_heights = []
    for item in boxed:
        x, y, w, h = item["box"]
        frames += f'<div class="dmg {_severity_class(item)}" style="left:{x:.1%};top:{y:.1%};width:{min(w, 1 - x):.1%};height:{min(h, 1 - y):.1%}"></div>'
        if "part" in item:
            top = _free_height(y, used_heights)
            side = f"left:{x:.1%}" if x < .5 else f"right:{max(0, 1 - x - w):.1%}"
            labels += f'<div class="plate tag {_severity_class(item)}" style="top:{top:.1%};{side}"><i></i><b>{_label(item, show_prices)}</b></div>'
    alt = ", ".join(dict.fromkeys(_label(i, False) for i in items)) or "Car"
    return f'<div class="photo"><img src="{image_url(photo)}" alt="{alt}">{frames}{labels}</div>'


def _severity_class(item):
    return item["severity"] if item["severity"] in core.SEV else "moderate"


def _label(item, show_price):
    name = f"{word(item['part'], PARTS_HI)} {word(item['type'], DAMAGE_HI).lower()}"
    return escape(name) + (f" <span>{inr(item['est'])}</span>" if show_price else "")


def _free_height(top, used):
    """Move a label down until it does not cover an earlier one."""
    while any(abs(top - other) < LABEL_HEIGHT for other in used):
        top += LABEL_HEIGHT / 2
    top = min(top, 1 - LABEL_HEIGHT)
    used.append(top)
    return top
