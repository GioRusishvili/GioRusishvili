"""The judge card: the latest accepted Codeforces submission being judged,
then live Codeforces and LeetCode stats."""

from __future__ import annotations

import math

from svgkit import FONT, THEMES, mono, svg_document, window

WIDTH, HEIGHT = 900, 330
PAD = 22

# Codeforces ranks: (lowest rating, name, dark colour, light colour)
RANKS = [
    (0, "newbie", "#8b949e", "#808080"),
    (1200, "pupil", "#3fb950", "#008000"),
    (1400, "specialist", "#39c5bb", "#03a89e"),
    (1600, "expert", "#6e9bff", "#0000ff"),
    (1900, "candidate master", "#d070ff", "#aa00aa"),
    (2100, "master", "#ffa040", "#ff8c00"),
    (2300, "international master", "#ffa040", "#ff8c00"),
    (2400, "grandmaster", "#ff5b5b", "#ff0000"),
    (2600, "international grandmaster", "#ff5b5b", "#ff0000"),
    (3000, "legendary grandmaster", "#ff5b5b", "#ff0000"),
]
LEETCODE_COLOURS = {"Easy": "#00b8a3", "Medium": "#ffb800", "Hard": "#ef4743"}


def rank_colour(rank: str | None, theme: str) -> str:
    for _, name, dark, light in RANKS:
        if name == (rank or "").lower():
            return dark if theme == "dark" else light
    return THEMES[theme]["muted"]


def test_frames(n: int) -> list[int]:
    """A handful of 'Running on test k' values, ending at n."""
    n = max(1, n)
    steps = min(n, 12)
    return sorted({max(1, round(n * (i + 1) / steps)) for i in range(steps)} | {1})


def verdict(cf: dict | None, t: dict, y: float) -> tuple[str, float]:
    sub = (cf or {}).get("last_accepted")
    out = []
    if not sub:
        out.append('<g class="in" style="animation-delay:.3s">'
                   + mono(PAD, y, [("$ ", "pr"), ("judge --status", ""), ("   waiting for the first data refresh…", "muted")], 15)
                   + "</g>")
        return "".join(out), 1.0

    head = [("$ ", "pr"), ("submit ", ""), (sub["problem"], "id"), (f' — {sub["name"]}', "")]
    lang = f'{sub["language"]}  #{sub["id"]}'
    out.append('<g class="in" style="animation-delay:.3s">' + mono(PAD, y, head, 15)
               + mono(WIDTH - PAD - len(lang) * 9, y, lang, 15, "muted") + "</g>")

    y2 = y + 28
    clock = 0.9
    frame = 0.13
    for k in test_frames(sub.get("tests", 1)):
        out.append(f'<g class="fr" style="animation-delay:{clock:.2f}s">'
                   + mono(PAD, y2, [("  ⟳ ", "warn"), (f"Running on test {k}", "warn")], 15) + "</g>")
        clock += frame
    detail = f'   {sub["time_ms"]} ms'
    if sub.get("memory_kb"):  # Codeforces reports 0 KB for some tiny solutions
        detail += f'   {sub["memory_kb"]} KB'
    out.append(f'<g class="in" style="animation-delay:{clock:.2f}s">'
               + mono(PAD, y2, [("  ✓ ", "ok"), ("Accepted", "ok b"), (detail, "muted")], 15) + "</g>")
    return "".join(out), clock + 0.3


def codeforces_panel(cf: dict | None, theme: str, x: float, y: float, w: float, h: float, at: float) -> str:
    t = THEMES[theme]
    out = [f'<g class="in" style="animation-delay:{at:.2f}s">',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{t["panel"]}" stroke="{t["border"]}"/>',
           mono(x + 16, y + 26, "CODEFORCES", 12, "muted b")]
    if not cf:
        out.append(mono(x + 16, y + 70, "stats appear after the first refresh", 13, "muted"))
        return "".join(out) + "</g>"

    colour = rank_colour(cf.get("rank"), theme)
    rating = cf.get("rating")
    out.append(mono(x + 16, y + 60, cf["handle"], 22, "b", f' style="fill:{colour}"'))
    out.append(mono(x + 16, y + 82, cf.get("rank", "unrated"), 13, "", f' style="fill:{colour}"'))
    if rating is not None:
        r = str(rating)
        out.append(mono(x + w - 16 - len(r) * 19.2, y + 62, r, 32, "b", f' style="fill:{colour}"'))
        mx = f'max {cf.get("max_rating", rating)}'
        out.append(mono(x + w - 16 - len(mx) * 7.8, y + 82, mx, 13, "muted"))

        # rating bar with the rank bands behind it
        bx, by, bw = x + 16, y + 106, w - 32
        lo = 800
        hi = max(2100, math.ceil((max(rating, cf.get("max_rating") or 0) + 200) / 100) * 100)
        pos = lambda v: bx + (min(max(v, lo), hi) - lo) / (hi - lo) * bw  # noqa: E731
        bounds = [r for r in RANKS] + [(10_000, "", "", "")]
        for (start, _, dark, light), (end, *_rest) in zip(bounds, bounds[1:]):
            if end <= lo or start >= hi:
                continue
            x1, x2 = pos(start), pos(end)
            out.append(f'<rect x="{x1:.1f}" y="{by}" width="{x2 - x1:.1f}" height="8" '
                       f'fill="{dark if theme == "dark" else light}" opacity=".35"/>')
        out.append(f'<rect class="grow" style="animation-delay:{at + .3:.2f}s" x="{bx:.1f}" y="{by}" '
                   f'width="{pos(rating) - bx:.1f}" height="8" fill="{colour}"/>')
        if cf.get("max_rating"):
            mxx = pos(cf["max_rating"])
            out.append(f'<line x1="{mxx:.1f}" y1="{by - 4}" x2="{mxx:.1f}" y2="{by + 12}" stroke="{t["muted"]}" stroke-dasharray="2 2"/>')
        out.append(mono(bx, by + 28, str(lo), 11, "faint"))
        out.append(mono(bx + bw - len(str(hi)) * 6.6, by + 28, str(hi), 11, "faint"))
    else:
        out.append(mono(x + 16, y + 116, "unrated — first contest coming up", 13, "muted"))

    solved = f'{cf.get("solved", 0)} problems solved'
    out.append(mono(x + 16, y + h - 18, solved, 13, ""))
    return "".join(out) + "</g>"


def leetcode_panel(lc: dict | None, theme: str, x: float, y: float, w: float, h: float, at: float) -> str:
    t = THEMES[theme]
    out = [f'<g class="in" style="animation-delay:{at:.2f}s">',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{t["panel"]}" stroke="{t["border"]}"/>',
           mono(x + 16, y + 26, "LEETCODE", 12, "muted b")]
    if not lc:
        out.append(mono(x + 16, y + 70, "stats appear after the first refresh", 13, "muted"))
        return "".join(out) + "</g>"

    total = str(lc["solved"]["All"])
    out.append(mono(x + 16, y + 62, total, 32, "b"))
    out.append(mono(x + 16 + len(total) * 19.2 + 10, y + 62, "solved", 14, "muted"))
    out.append(mono(x + w - 16 - len(lc["user"]) * 7.8, y + 26, lc["user"], 13, "muted"))
    bar_x, bar_w = x + 96, w - 96 - 16 - 92
    for i, level in enumerate(("Easy", "Medium", "Hard")):
        by = y + 90 + i * 26
        solved, avail = lc["solved"][level], max(1, lc["total"][level])
        colour = LEETCODE_COLOURS[level]
        out.append(mono(x + 16, by + 8, level, 13, "", f' style="fill:{colour}"'))
        out.append(f'<rect x="{bar_x:.1f}" y="{by}" width="{bar_w:.1f}" height="8" rx="4" fill="{colour}" opacity=".18"/>')
        out.append(f'<rect class="grow" style="animation-delay:{at + .3 + i * .12:.2f}s" x="{bar_x:.1f}" y="{by}" '
                   f'width="{max(8, bar_w * solved / avail):.1f}" height="8" rx="4" fill="{colour}"/>')
        label = f"{solved} / {lc['total'][level]}"
        out.append(mono(x + w - 16 - len(label) * 7.8, by + 8, label, 13, "muted"))
    return "".join(out) + "</g>"


def build(theme: str, cf: dict | None, lc: dict | None) -> str:
    t = THEMES[theme]
    top, panels_at = verdict(cf, t, 70)
    py, ph = 128, HEIGHT - 128 - 20
    pw = (WIDTH - PAD * 2 - 16) / 2
    body = (
        window(WIDTH, HEIGHT, t, "judge — live competitive programming stats")
        + top
        + codeforces_panel(cf, theme, PAD, py, pw, ph, panels_at)
        + leetcode_panel(lc, theme, PAD + pw + 16, py, pw, ph, panels_at + .15)
    )
    style = (
        f"text{{font-family:{FONT};font-size:15px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.id{{fill:{t['accent']};font-weight:700}}"
        f".muted{{fill:{t['muted']}}}.faint{{fill:{t['faint']}}}.warn{{fill:{t['warn']}}}"
        f".ok{{fill:{t['ok']}}}.b{{font-weight:700}}"
        ".in{animation:in .4s ease-out both}"
        ".fr{opacity:0;animation:fr .13s steps(1)}"
        ".grow{transform-box:fill-box;transform-origin:left;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) both}"
        "@keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}"
        "@keyframes fr{0%,100%{opacity:1}}"
        "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    desc = "Codeforces: " + (
        f"{cf['handle']}, {cf.get('rank')}, rating {cf.get('rating')} (max {cf.get('max_rating')}), {cf.get('solved')} solved."
        if cf else "no data yet.") + " LeetCode: " + (
        f"{lc['solved']['All']} solved ({lc['solved']['Easy']} easy, {lc['solved']['Medium']} medium, {lc['solved']['Hard']} hard)."
        if lc else "no data yet.")
    return svg_document(WIDTH, HEIGHT, "Competitive programming stats", desc, style, body)


def main(out_dir: str, cf, lc) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/judge-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, cf, lc))
