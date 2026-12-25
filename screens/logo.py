"""The logo: a car with a tick cut into it. Its colours and movement are in assets/style.css."""
_BODY = "M8 40v-6c0-3.4 2-5.6 5.3-6.3l5.2-1.1 7.2-8.6c1.8-2.2 4.2-3.3 7-3.300h6.5c3.2 0 5.9 1.5 7.6 4.2l4.7 7.6c3 .9 4.5 3 4.5 6.2V40c0 2.2-1.3 3.5-3.5 3.5h-41C9.3 43.5 8 42.2 8 40z"
LOGO = ('<svg class="logo" viewBox="0 0 64 64" aria-hidden="true"><rect class="tile" width="64" height="64" rx="18"/>'
        f'<g class="car" transform="translate(-1.5 -1)"><path class="body" d="{_BODY}"/><circle class="wheel" cx="20" cy="44" r="6.5"/><circle class="wheel" cx="44" cy="44" r="6.5"/>'
        '<path class="tick" pathLength="1" d="M24.5 28.5l6 6 11-12"/></g></svg>')
