"""Shared helpers for the profile SVGs: themes, escaping and monospace text.

GitHub shows README images through an <img>, so the SVGs can use CSS and
keyframe animations but no JavaScript, no external fonts and no links.
Text uses the reader's system monospace font; every line gets a fixed
``textLength`` so columns line up whatever that font is.
"""

from __future__ import annotations

import html

FONT = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
NBSP = " "

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "panel": "#161b22",
        "border": "#30363d",
        "bar": "#21262d",
        "text": "#c9d1d9",
        "muted": "#8b949e",
        "faint": "#484f58",
        "prompt": "#7ee787",
        "keyword": "#ff7b72",
        "ident": "#d2a8ff",
        "string": "#a5d6ff",
        "number": "#79c0ff",
        "accent": "#58a6ff",
        "ok": "#3fb950",
        "warn": "#d29922",
        "cursor": "#c9d1d9",
        "grid": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "cf": ["#161b22", "#0c2d6b", "#1158c7", "#388bfd", "#79c0ff"],
        "lc": ["#161b22", "#4b2900", "#9e6a03", "#d29922", "#e3b341"],
        "visit": "#8957e5",
        "flash": "#d2a8ff",
        "path": "#ffa657",
    },
    "light": {
        "bg": "#ffffff",
        "panel": "#f6f8fa",
        "border": "#d0d7de",
        "bar": "#eaeef2",
        "text": "#1f2328",
        "muted": "#656d76",
        "faint": "#afb8c1",
        "prompt": "#1a7f37",
        "keyword": "#cf222e",
        "ident": "#8250df",
        "string": "#0a3069",
        "number": "#0550ae",
        "accent": "#0969da",
        "ok": "#1a7f37",
        "warn": "#9a6700",
        "cursor": "#1f2328",
        "grid": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "cf": ["#ebedf0", "#b6e3ff", "#54aeff", "#0969da", "#0a3069"],
        "lc": ["#ebedf0", "#fff1b8", "#f2cc60", "#d4a72c", "#9a6700"],
        "visit": "#c297ff",
        "flash": "#8250df",
        "path": "#bc4c00",
    },
}


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def mono(x: float, y: float, segments, size: float, cls: str = "", extra: str = "") -> str:
    """One line of monospace text with a fixed width.

    ``segments`` is a list of (text, css_class) pairs, or a plain string.
    Spaces become no-break spaces so runs of them are never collapsed.
    """
    if isinstance(segments, str):
        segments = [(segments, "")]
    length = sum(len(t) for t, _ in segments)
    if length == 0:
        return ""
    parts = []
    for text, c in segments:
        t = esc(text.replace(" ", NBSP))
        parts.append(f'<tspan class="{c}">{t}</tspan>' if c else t)
    width = length * size * 0.6
    cls_attr = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}"{cls_attr} textLength="{width:.1f}" '
        f'lengthAdjust="spacingAndGlyphs"{extra}>{"".join(parts)}</text>'
    )


def svg_document(width: int, height: int, title: str, desc: str, style: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">'
        f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
        f"<style>{style}</style>{body}</svg>\n"
    )


def window(width: int, height: int, t: dict, title: str, size: float = 12) -> str:
    """A terminal-style window frame with a title bar."""
    tw = len(title) * size * 0.6
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>'
        f'<path d="M0.5 36V10.5a10 10 0 0 1 10-10h{width - 21}a10 10 0 0 1 10 10V36z" fill="{t["bar"]}"/>'
        f'<line x1="0.5" y1="36" x2="{width - 0.5}" y2="36" stroke="{t["border"]}"/>'
        f'<circle cx="20" cy="18" r="6" fill="#ff5f57"/>'
        f'<circle cx="40" cy="18" r="6" fill="#febc2e"/>'
        f'<circle cx="60" cy="18" r="6" fill="#28c840"/>'
        + mono((width - tw) / 2, 22, title, size, "muted")
    )


def keyframes(name: str, period: float, stops) -> str:
    """@keyframes from (seconds, css) stops; times become percentages of period."""
    merged: dict[float, list[str]] = {}
    for sec, css in stops:
        pct = round(min(max(sec / period, 0), 1) * 100, 2)
        merged.setdefault(pct, []).append(css)
    body = "".join(f"{pct}%{{{';'.join(css)}}}" for pct, css in sorted(merged.items()))
    return f"@keyframes {name}{{{body}}}"
