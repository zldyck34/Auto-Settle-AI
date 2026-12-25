"""Line icons for card headings."""
_PATHS = {
    "price": "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6",
    "scan": "M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M4 12h16",
    "compare": "M7 4v16M3 8l4-4 4 4M17 20V4M13 16l4 4 4-4",
    "chart": "M4 20h16M7 16v-5M12 16V6M17 16v-8",
}


def heading(icon, title):
    return f'<div class="card-head"><svg viewBox="0 0 24 24" class="{icon}" aria-hidden="true"><path d="{_PATHS[icon]}"/></svg><h3>{title}</h3></div>'
