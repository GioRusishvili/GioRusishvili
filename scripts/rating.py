"""Codeforces rating history as a line chart over the rank bands."""

from __future__ import annotations

import datetime as dt

from judge import RANKS, rank_colour
from svgkit import FONT, THEMES, mono, svg_document, window

WIDTH, HEIGHT = 900, 300
LEFT, RIGHT, TOP, BOTTOM = 72, 870, 96, 236
DRAW = (0.6, 2.8)   # seconds over which the line draws


def rank_for(rating: int) -> str:
    return [name for lo, name, *_ in RANKS if rating >= lo][-1]


def build(theme: str, cf: dict | None) -> str:
    t = THEMES[theme]
    body = [window(WIDTH, HEIGHT, t, "rating — codeforces.com/profile/" + ((cf or {}).get("handle") or "GioRuso"))]
    history = (cf or {}).get("history") or []
    handle = (cf or {}).get("handle", "GioRuso")
    body.append(mono(22, 62, [("$ ", "pr"), ("./rating ", ""), ("--handle ", "muted"), (handle, "num")], 14))

    style_extra = ""
    if not history:
        body.append(mono(22, 150, "no rated contests yet — the chart starts after the first one", 14, "muted"))
    else:
        ratings = [h["rating"] for h in history]
        last = history[-1]
        delta = last["rating"] - last["old"]
        colour = rank_colour(rank_for(last["rating"]), theme)
        cur = str(last["rating"])
        dtxt = f"{'+' if delta >= 0 else ''}{delta}"
        body.append(mono(WIDTH - 22 - len(cur) * 14.4 - len(dtxt) * 8.4 - 12, 64, cur, 24, "b", f' style="fill:{colour}"'))
        body.append(mono(WIDTH - 22 - len(dtxt) * 8.4, 64, dtxt, 14, "ok" if delta >= 0 else "bad"))

        lo = max(0, (min(ratings) - 150) // 100 * 100)
        # the next rank up is the target: always keep its threshold in view
        target = next(((start, name) for start, name, *_ in RANKS if start > max(ratings)), None)
        hi = (max(ratings) + 250) // 100 * 100
        if target:
            hi = max(hi, target[0] + 200)
        if hi - lo < 600:
            hi = lo + 600
        y = lambda r: BOTTOM - (r - lo) / (hi - lo) * (BOTTOM - TOP)  # noqa: E731

        # rank bands and their threshold labels
        bounds = list(RANKS) + [(10_000, "", "", "")]
        for (start, name, dark, light), (end, *_r) in zip(bounds, bounds[1:]):
            if end <= lo or start >= hi:
                continue
            y1, y2 = y(min(end, hi)), y(max(start, lo))
            body.append(f'<rect x="{LEFT}" y="{y1:.1f}" width="{RIGHT - LEFT}" height="{y2 - y1:.1f}" '
                        f'fill="{dark if theme == "dark" else light}" opacity="{.12 if theme == "dark" else .1}"/>')
            if start > lo:
                body.append(mono(LEFT - 10 - len(str(start)) * 6.6, y(start) + 4, str(start), 11, "muted"))
                body.append(f'<line x1="{LEFT}" y1="{y(start):.1f}" x2="{RIGHT}" y2="{y(start):.1f}" '
                            f'stroke="{t["border"]}" stroke-dasharray="3 4"/>')

        if target:
            ty = y(target[0])
            tc = rank_colour(target[1], theme)
            label = f"next: {target[1]} ↑"
            body.append(f'<line x1="{LEFT}" y1="{ty:.1f}" x2="{RIGHT}" y2="{ty:.1f}" stroke="{tc}" '
                        f'stroke-width="1.5" stroke-dasharray="6 5" opacity=".8"/>')
            body.append(mono(RIGHT - 8 - len(label) * 7.2, ty - 7, label, 12, "", f' style="fill:{tc}"'))

        n = len(history)
        xs = [LEFT + 20 + (RIGHT - LEFT - 40) * (i / (n - 1) if n > 1 else 0.5) for i in range(n)]
        pts = [(x, y(r)) for x, r in zip(xs, ratings)]
        if n > 1:
            d = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
            body.append(f'<path class="line" d="{d}" pathLength="1000"/>')
        for i, ((px, py), h) in enumerate(zip(pts, history)):
            at = DRAW[0] + (DRAW[1] - DRAW[0]) * (i / (n - 1) if n > 1 else 1)
            c = rank_colour(rank_for(h["rating"]), theme)
            body.append(f'<circle class="dot" style="animation-delay:{at:.2f}s" cx="{px:.1f}" cy="{py:.1f}" '
                        f'r="4" fill="{c}" stroke="{t["bg"]}" stroke-width="2"/>')
        lx, ly = pts[-1]
        body.append(f'<circle class="pulse" cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="none" stroke="{colour}" stroke-width="2"/>')

        first = dt.date.fromisoformat(history[0]["date"]).strftime("%b %Y")
        lastd = dt.date.fromisoformat(last["date"]).strftime("%b %Y")
        body.append(mono(xs[0] - len(first) * 3.3, BOTTOM + 18, first, 11, "muted"))
        if n > 1:
            body.append(mono(xs[-1] - len(lastd) * 3.3, BOTTOM + 18, lastd, 11, "muted"))

        contests = f"{n} rated contest{'s' if n != 1 else ''}"
        footer = [(contests, ""), ("  ·  max ", "muted"), (str(max(ratings)), "num"),
                  ("  ·  last: ", "muted"), (last["contest"][:58], "")]
        body.append(mono(22, HEIGHT - 20, footer, 13))
        style_extra = (
            f".line{{fill:none;stroke:{colour};stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round;"
            f"stroke-dasharray:1000;animation:draw {DRAW[1] - DRAW[0]:.2f}s ease-in-out {DRAW[0]}s both}}"
            ".dot{animation:pop .35s ease-out both;transform-box:fill-box;transform-origin:center}"
            f".pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out {DRAW[1]:.2f}s infinite both}}"
            "@keyframes draw{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}"
            "@keyframes pop{from{opacity:0;transform:scale(0)}to{opacity:1;transform:none}}"
            "@keyframes pulse{0%{opacity:.9;transform:scale(1)}100%{opacity:0;transform:scale(3.2)}}"
        )

    style = (
        f"text{{font-family:{FONT};font-size:14px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.num{{fill:{t['number']}}}.muted{{fill:{t['muted']}}}"
        f".ok{{fill:{t['ok']}}}.bad{{fill:{t['keyword']}}}.b{{font-weight:700}}"
        + style_extra
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.pulse{display:none}}"
    )
    if history:
        desc = (f"Codeforces rating over {len(history)} contests, from {history[0]['rating']} "
                f"to {history[-1]['rating']} (max {max(h['rating'] for h in history)}).")
    else:
        desc = "No rated Codeforces contests yet."
    return svg_document(WIDTH, HEIGHT, "Codeforces rating history", desc, style, "".join(body))


def main(out_dir: str, cf) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/rating-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, cf))
