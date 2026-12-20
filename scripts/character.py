"""The header: Giorgi as an RPG character sheet.

A "PRESS START" screen gives way to the sheet. The level comes from the
total number of solved problems (1 solved problem = 1 XP), and the XP bar
fills, overflows into a LEVEL UP and settles at the current level. Then the
stat bars fill, the inventory (languages, databases, tools) pops in slot by
slot, and the quest log types out the main quest and the latest commits.

Headings and numbers use a small bitmap font drawn with rectangles, so they
look the same on every machine; everything else is the system monospace font.
"""

from __future__ import annotations

import datetime as dt
import math

from svgkit import FONT, THEMES, mono, svg_document

WIDTH = 900
PAD = 28
BOOT = 1.5         # seconds the PRESS START screen stays up

CLASS_NAME = "Back-end Mage"
ROLE = "CS student, Free University of Tbilisi"
MAIN_QUEST = "Build a developer analytics platform"

# (name, category); the category sets the item's icon and rarity colour
INVENTORY = [
    ("C", "lang"), ("C++", "lang"), ("TypeScript", "lang"), ("SQL", "lang"),
    ("PostgreSQL", "db"), ("SQL Server", "db"),
    ("Next.js", "tool"), ("Prisma", "tool"), ("Docker", "tool"), ("Linux", "tool"),
]
SLOTS = 12          # two rows of six; the last ones stay empty

# Stat bars fill towards the next milestone above the value.
MILESTONES = [10, 25, 50, 100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000]
# Codeforces rating milestones are the rank thresholds.
CF_RANKS = [1200, 1400, 1600, 1900, 2100, 2300, 2400, 2600, 3000, 4000]

# --- a 5x7 bitmap font ---------------------------------------------------------

GLYPHS = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.",
    "J": "..###|...#.|...#.|...#.|#..#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.",
    "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    "?": ".###.|#...#|....#|...#.|..#..|.....|..#..",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    "-": ".....|.....|.....|.###.|.....|.....|.....",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    ".": ".....|.....|.....|.....|.....|.....|..#..",
    " ": ".....|.....|.....|.....|.....|.....|.....",
}


def pixel_path(x: float, y: float, rows: list[str], s: float, on: str = "#") -> str:
    """Path data for the lit pixels of a bitmap, one subpath per horizontal run."""
    d = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] in on:
                start = c
                while c < len(row) and row[c] in on:
                    c += 1
                w = (c - start) * s
                d.append(f"M{x + start * s:g} {y + r * s:g}h{w:g}v{s:g}h{-w:g}z")
            else:
                c += 1
    return "".join(d)


def pixel_text(x: float, y: float, text: str, s: float) -> str:
    """Path data for text in the bitmap font; (x, y) is the top-left corner."""
    d = []
    for i, ch in enumerate(text.upper()):
        rows = GLYPHS.get(ch, GLYPHS["?"]).split("|")
        d.append(pixel_path(x + i * 6 * s, y, rows, s))
    return "".join(d)


def pixel_width(text: str, s: float) -> float:
    return (len(text) * 6 - 1) * s


# --- sprites ------------------------------------------------------------------

# 16x16 portrait. h hair, s skin, e eyes, g glasses, l lens glint, m mouth, n neck shadow,
# c hoodie, d hoodie shade, w drawstrings
AVATAR = [
    "................",
    ".....hhhhhh.....",
    "...hhhhhhhhhh...",
    "..hhhhhhhhhhhh..",
    "..hhhhhhhhhhhh..",
    "..hhsshhhsshhh..",
    "..hssssssssssh..",
    "..sggggssggggs..",
    "..sgelggggelgs..",
    "..sggggssggggs..",
    "...ssssssssss...",
    "....sssmmsss....",
    ".....nnnnnn.....",
    "..ccccdwwdcccc..",
    ".cccccdwwdccccc.",
    ".cccccdwwdccccc.",
]

ICONS = {
    # a spell scroll
    "lang": [
        ".oooooo.",
        "oxxxxxxo",
        ".o----o.",
        ".o-xx-o.",
        ".o----o.",
        ".o-xx-o.",
        "oxxxxxxo",
        ".oooooo.",
    ],
    # a crystal
    "db": [
        "..oooo..",
        ".oxxxxo.",
        "oxx--xxo",
        "oooooooo",
        ".ox--xo.",
        "..oxxo..",
        "...oo...",
        "........",
    ],
    # a hammer
    "tool": [
        "oooooooo",
        "oxxxxxxo",
        "oooooooo",
        "...ox...",
        "...ox...",
        "...ox...",
        "...ox...",
        "...oo...",
    ],
}

PALETTE = {
    "dark": {
        "hair": "#3b2a20", "skin": "#e0ac85", "eye": "#0d1117", "glass": "#1b1f24", "lens": "#a5d6ff",
        "mouth": "#b5735a", "neck": "#c48f6c", "hood": "#388bfd", "hood2": "#1f6feb",
        "string": "#c9d1d9", "portrait": "#0f2747",
        "gold": "#e3b341", "xp": "#e3b341", "xp2": "#9e6a03",
        "lang": "#58a6ff", "db": "#d2a8ff", "tool": "#ffa657",
        "str": "#ff7b72", "int": "#d2a8ff", "dex": "#79c0ff", "sta": "#3fb950",
    },
    "light": {
        "hair": "#3b2a20", "skin": "#e8b48f", "eye": "#1f2328", "glass": "#1f2328", "lens": "#b6e3ff",
        "mouth": "#b5735a", "neck": "#cf9a76", "hood": "#0969da", "hood2": "#0550ae",
        "string": "#ffffff", "portrait": "#ddf4ff",
        "gold": "#9a6700", "xp": "#d4a72c", "xp2": "#9a6700",
        "lang": "#0969da", "db": "#8250df", "tool": "#bc4c00",
        "str": "#cf222e", "int": "#8250df", "dex": "#0550ae", "sta": "#1a7f37",
    },
}


def level_of(xp: int) -> tuple[int, int, int]:
    """Level and the XP where it starts and the next one starts: level = floor(sqrt(xp))."""
    lv = math.isqrt(max(0, xp))
    return lv, lv * lv, (lv + 1) ** 2


def next_milestone(value: int, marks: list[int]) -> int:
    return next((m for m in marks if m > value), marks[-1])


def short_date(iso: str) -> str:
    try:
        return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return ""


# --- the card -----------------------------------------------------------------

def build(theme: str, cf=None, lc=None, contrib=None, commits=None) -> str:
    t = THEMES[theme]
    p = PALETTE[theme]
    body, defs, keyframes = [], [], []

    cf_solved = (cf or {}).get("solved")
    lc_solved = ((lc or {}).get("solved") or {}).get("All")
    has_xp = cf_solved is not None or lc_solved is not None
    xp = (cf_solved or 0) + (lc_solved or 0)
    lv, lv_start, lv_next = level_of(xp)

    # ---- header: portrait, name, class, XP bar, level -------------------------
    T_SHEET = BOOT + 0.1
    px, py, ps = PAD, 26, 6                       # portrait corner and pixel size
    size = 16 * ps
    body.append(f'<g class="pop" style="animation-delay:{T_SHEET:.2f}s">'
                f'<rect x="{px - 4}" y="{py - 4}" width="{size + 8}" height="{size + 8}" rx="6" '
                f'fill="{p["portrait"]}" stroke="{t["border"]}" stroke-width="2"/>')
    colours = {"h": p["hair"], "s": p["skin"], "e": p["eye"], "g": p["glass"], "l": p["lens"], "m": p["mouth"],
               "n": p["neck"], "c": p["hood"], "d": p["hood2"], "w": p["string"]}
    for key, colour in colours.items():
        d = pixel_path(px, py, AVATAR, ps, key)
        if d:
            body.append(f'<path d="{d}" fill="{colour}"/>')
    # closed eyes, shown for a moment every few seconds
    lids = pixel_path(px, py, [row.replace("e", "L") for row in AVATAR], ps, "L")
    body.append(f'<path class="lid" d="{lids}" fill="{p["skin"]}"/></g>')

    hx = px + size + 28
    name = "GIORGI RUSISHVILI"
    body.append(f'<path class="slide" style="animation-delay:{T_SHEET + 0.15:.2f}s" '
                f'd="{pixel_text(hx, 30, name, 3)}" fill="{t["text"]}"/>')
    body.append(f'<g class="slide" style="animation-delay:{T_SHEET + 0.3:.2f}s">'
                + mono(hx, 76, [(CLASS_NAME, "gold"), ("  ·  ", "faint"), (ROLE, "muted")], 14) + "</g>")

    # XP bar
    T_XP = T_SHEET + 0.6
    bx, by, bw, bh = hx + 34, 96, 420, 14
    body.append(f'<g class="slide" style="animation-delay:{T_SHEET + 0.45:.2f}s">'
                f'<path d="{pixel_text(hx, by + 0.5, "XP", 2)}" fill="{p["gold"]}"/>'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="3" fill="{t["panel"]}" stroke="{t["border"]}"/>')
    if has_xp:
        frac = (xp - lv_start) / (lv_next - lv_start)
        fw = max(2.0, (bw - 4) * frac)
        defs.append(f'<clipPath id="xpclip"><rect x="{bx + 2}" y="{by + 2}" width="{fw:.1f}" height="{bh - 4}" rx="2"/></clipPath>')
        # first the bar overflows (the level up), then it refills to where it is now
        body.append(f'<rect class="ovf" style="animation-delay:{T_XP:.2f}s" x="{bx + 2}" y="{by + 2}" '
                    f'width="{bw - 4}" height="{bh - 4}" rx="2" fill="{p["xp"]}"/>')
        body.append(f'<g clip-path="url(#xpclip)"><rect class="fill" style="animation-delay:{T_XP + 1.0:.2f}s;animation-duration:.7s" '
                    f'x="{bx + 2}" y="{by + 2}" width="{fw:.1f}" height="{bh - 4}" fill="{p["xp"]}"/>'
                    f'<rect class="shine" x="{bx + 2}" y="{by + 2}" width="40" height="{bh - 4}" fill="#fff" opacity=".35"/></g>')
        label = [(f"{xp}", "b"), (f" / {lv_next}", "muted"), (" solved", "faint")]
    else:
        label = [("waiting for data…", "muted")]
    body.append(mono(bx + bw + 12, by + 11.5, label, 12) + "</g>")

    # level box
    lx, ly, lw, lh = WIDTH - PAD - 104, 22, 104, 96
    body.append(f'<g class="pop" style="animation-delay:{T_SHEET + 0.2:.2f}s">'
                f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="6" fill="{t["panel"]}" '
                f'stroke="{p["gold"]}" stroke-width="2"/>'
                f'<path d="{pixel_text(lx + (lw - pixel_width("LEVEL", 2)) / 2, ly + 12, "LEVEL", 2)}" fill="{p["gold"]}"/></g>')

    def big_number(text: str) -> str:
        s = 6 if len(text) <= 2 else 4
        return pixel_text(lx + (lw - pixel_width(text, s)) / 2, ly + 34 + (42 - 7 * s) / 2, text, s)

    if has_xp:
        if lv > 1:
            body.append(f'<path class="was" style="animation-duration:{T_XP + 0.85:.2f}s" '
                        f'd="{big_number(str(lv - 1))}" fill="{t["text"]}"/>')
        body.append(f'<path class="in" style="animation-delay:{T_XP + 0.85 if lv > 1 else T_SHEET + 0.2:.2f}s" '
                    f'd="{big_number(str(lv))}" fill="{t["text"]}"/>')
        body.append(f'<rect class="flash" style="animation-delay:{T_XP + 0.8:.2f}s" x="{lx}" y="{ly}" '
                    f'width="{lw}" height="{lh}" rx="6" fill="{p["gold"]}"/>')
        up = "LEVEL UP!"
        body.append(f'<path class="float" style="animation-delay:{T_XP + 0.8:.2f}s" '
                    f'd="{pixel_text(bx + bw - pixel_width(up, 2), by + 22, up, 2)}" fill="{p["gold"]}"/>')
    else:
        body.append(f'<path d="{big_number("?")}" fill="{t["muted"]}"/>')

    # ---- stats and inventory ---------------------------------------------------
    T_COLS = T_XP + 1.6
    top = 150
    body.append(f'<line class="in" style="animation-delay:{T_COLS - 0.2:.2f}s" x1="{PAD}" y1="{top}" '
                f'x2="{WIDTH - PAD}" y2="{top}" stroke="{t["border"]}" stroke-dasharray="4 4"/>')

    def heading(x, y, text, delay):
        return (f'<g class="in" style="animation-delay:{delay:.2f}s">'
                f'<path d="M{x} {y + 3}h8v8h-8z" transform="rotate(45 {x + 4} {y + 7})" fill="{p["gold"]}"/>'
                f'<path d="{pixel_text(x + 18, y, text, 2)}" fill="{t["text"]}"/></g>')

    body.append(heading(PAD, top + 18, "STATS", T_COLS))
    rating = (cf or {}).get("rating")
    stats = [
        ("STR", "Codeforces solved", cf_solved, MILESTONES, p["str"]),
        ("INT", "LeetCode solved", lc_solved, MILESTONES, p["int"]),
        ("DEX", "Codeforces rating", rating, CF_RANKS, p["dex"]),
        ("STA", "GitHub contributions, past year", (contrib or {}).get("total"), MILESTONES, p["sta"]),
    ]
    sx, sbx, sbw = PAD, PAD + 58, 270
    for i, (abbr, label, value, marks, colour) in enumerate(stats):
        y = top + 54 + i * 36
        at = T_COLS + 0.2 + i * 0.15
        body.append(f'<g class="in" style="animation-delay:{at:.2f}s">'
                    f'<path d="{pixel_text(sx, y + 1, abbr, 2)}" fill="{colour}"/>'
                    + mono(sbx, y - 2, label, 11, "muted")
                    + f'<rect x="{sbx}" y="{y + 4}" width="{sbw}" height="10" rx="2" fill="{t["panel"]}" stroke="{t["border"]}"/>')
        if value is not None:
            cap = next_milestone(value, marks)
            w = max(1.0, (sbw - 2) * min(1.0, value / cap))
            body.append(f'<rect class="fill" style="animation-delay:{at + 0.1:.2f}s" x="{sbx + 1}" y="{y + 5}" '
                        f'width="{w:.1f}" height="8" rx="1.5" fill="{colour}"/>')
            body.append(mono(sbx + sbw + 12, y + 14, [(str(value), "b"), (f"/{cap}", "faint")], 13))
        else:
            body.append(mono(sbx + sbw + 12, y + 14, "—", 13, "faint"))
        body.append("</g>")

    ix = 470
    body.append(heading(ix, top + 18, "INVENTORY", T_COLS + 0.1))
    legend = [("■", "lang"), (" lang  ", "muted"), ("■", "db"), (" db  ", "muted"), ("■", "tool"), (" tool", "muted")]
    lw_ = sum(len(s) for s, _ in legend) * 11 * 0.6
    body.append(f'<g class="in" style="animation-delay:{T_COLS + 0.1:.2f}s">'
                + mono(WIDTH - PAD - lw_, top + 31, legend, 11) + "</g>")
    slot, cols = 52, 6
    gap = (WIDTH - PAD - ix - cols * slot) / (cols - 1)
    T_INV = T_COLS + 0.35
    for k in range(SLOTS):
        r, c = divmod(k, cols)
        x = ix + c * (slot + gap)
        y = top + 44 + r * 84
        item = INVENTORY[k] if k < len(INVENTORY) else None
        at = T_INV + k * 0.09
        if item is None:
            body.append(f'<rect class="in" style="animation-delay:{at:.2f}s" x="{x:.1f}" y="{y}" width="{slot}" '
                        f'height="{slot}" rx="5" fill="none" stroke="{t["border"]}" stroke-dasharray="3 3"/>')
            continue
        name_, cat = item
        colour = p[cat]
        icon = ICONS[cat]
        isz = 4
        ox, oy = x + (slot - 8 * isz) / 2, y + (slot - 8 * isz) / 2
        body.append(
            f'<g class="pop" style="animation-delay:{at:.2f}s">'
            f'<rect x="{x:.1f}" y="{y}" width="{slot}" height="{slot}" rx="5" fill="{t["panel"]}" '
            f'stroke="{colour}" stroke-width="2"/>'
            f'<path d="{pixel_path(ox, oy, icon, isz, "o")}" fill="{colour}"/>'
            f'<path d="{pixel_path(ox, oy, icon, isz, "x")}" fill="{colour}" opacity=".45"/>'
            f'<path d="{pixel_path(ox, oy, icon, isz, "-")}" fill="{t["text"]}" opacity=".25"/></g>'
        )
        nw = len(name_) * 10.5 * 0.6
        body.append(f'<g class="in" style="animation-delay:{at + 0.1:.2f}s">'
                    + mono(x + (slot - nw) / 2, y + slot + 15, name_, 10.5, "muted") + "</g>")

    # ---- quests ----------------------------------------------------------------
    qtop = top + 44 + 2 * 84 + 8
    T_Q = T_INV + SLOTS * 0.09 + 0.3
    body.append(f'<line class="in" style="animation-delay:{T_Q - 0.2:.2f}s" x1="{PAD}" y1="{qtop}" '
                f'x2="{WIDTH - PAD}" y2="{qtop}" stroke="{t["border"]}" stroke-dasharray="4 4"/>')
    body.append(heading(PAD, qtop + 18, "QUEST LOG", T_Q))

    size_q, cw = 13, 13 * 0.6
    lines = [([("MAIN QUEST  ", "gold"), (MAIN_QUEST, "b")], "main", "")]
    for c in (commits or [])[:2]:
        msg = c["message"]
        if len(msg) > 72:
            msg = msg[:71] + "…"
        lines.append(([("✓ ", "ok"), (msg, "")], "done", f'{c["repo"]} · {short_date(c.get("date", ""))}'))
    clock = T_Q + 0.3
    y = qtop + 58
    for i, (segs, kind, right) in enumerate(lines):
        n = sum(len(s) for s, _ in segs)
        x0 = PAD + 22
        dur = n / 60
        keyframes.append(f"@keyframes q{i}{{to{{transform:translateX({n * cw:.1f}px)}}}}")
        marker = ""
        if kind == "main":
            marker = (f'<path class="bob" d="M{PAD + 2} {y - 11}l9 5.5l-9 5.5z" fill="{p["gold"]}"/>')
        body.append(f'<g class="in" style="animation-delay:{clock:.2f}s">{marker}'
                    + mono(x0, y, segs, size_q)
                    + f'<rect class="cover" style="animation:q{i} {dur:.2f}s steps({n + 1},jump-none) {clock:.2f}s both" '
                    f'x="{x0 - 1}" y="{y - size_q - 2}" width="{n * cw + 4:.1f}" height="{size_q + 8}" fill="{t["bg"]}"/></g>')
        end = clock + dur
        if kind == "main":
            dots = "".join(f'<tspan class="dot" style="animation-delay:{j * 0.25:.2f}s">.</tspan>' for j in range(3))
            rx = WIDTH - PAD - 14 * 12 * 0.6
            body.append(f'<g class="in" style="animation-delay:{end:.2f}s">'
                        f'<text x="{rx:.1f}" y="{y}" class="muted" style="font-size:12px">IN{chr(160)}PROGRESS{dots}</text></g>')
        else:
            rw = len(right) * 12 * 0.6
            body.append(f'<g class="in" style="animation-delay:{end:.2f}s">'
                        + mono(WIDTH - PAD - rw, y, right, 12, "faint") + "</g>")
            body.append(f'<g class="float" style="animation-delay:{end:.2f}s">'
                        + mono(PAD + 22 + n * cw + 10, y, "+XP", 12, "gold") + "</g>")
        clock = end + 0.25
        y += 28
    if len(lines) == 1:
        body.append(f'<g class="in" style="animation-delay:{clock:.2f}s">'
                    + mono(PAD + 22, y, "no completed quests yet: waiting for data…", 13, "faint") + "</g>")
        y += 28
    height = y + 4

    # ---- PRESS START ------------------------------------------------------------
    ps_text = "PRESS START"
    pw = pixel_width(ps_text, 4)
    boot = (f'<g class="boot"><rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="10" fill="{t["bg"]}" '
            f'stroke="{t["border"]}" stroke-width="2"/>'
            f'<path class="blinkfast" d="{pixel_text((WIDTH - pw) / 2, height / 2 - 14, ps_text, 4)}" fill="{p["gold"]}"/></g>')

    # the borders go on top, so the typing covers can never hide them
    backdrop = f'<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="10" fill="{t["bg"]}"/>'
    frame = (f'<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="10" fill="none" '
             f'stroke="{t["border"]}" stroke-width="2"/>'
             f'<rect x="7" y="7" width="{WIDTH - 14}" height="{height - 14}" rx="6" fill="none" '
             f'stroke="{t["border"]}" opacity=".6"/>')
    corners = "".join(
        f'<rect x="{x}" y="{y_}" width="6" height="6" fill="{p["gold"]}"/>'
        for x, y_ in ((4, 4), (WIDTH - 10, 4), (4, height - 10), (WIDTH - 10, height - 10))
    )

    style = (
        f"text{{font-family:{FONT};font-size:13px;fill:{t['text']}}}"
        f".b{{font-weight:700}}.muted{{fill:{t['muted']}}}.faint{{fill:{t['faint']}}}"
        f".gold{{fill:{p['gold']};font-weight:700}}.ok{{fill:{t['ok']};font-weight:700}}"
        f".lang{{fill:{p['lang']}}}.db{{fill:{p['db']}}}.tool{{fill:{p['tool']}}}"
        ".pop,.fill{transform-box:fill-box}"
        ".pop{transform-origin:center;animation:pop .4s cubic-bezier(.3,1.7,.5,1) both}"
        ".fill{transform-origin:left;animation:fill .8s ease-out both}"
        ".in{animation:appear .25s linear both}"
        ".slide{animation:slide .35s ease-out both}"
        ".boot{animation:hide .01s linear both;animation-delay:" + f"{BOOT:.2f}s" + "}"
        ".blinkfast{animation:blink .5s steps(1) infinite}"
        f".ovf{{opacity:0;transform-box:fill-box;transform-origin:left;animation:ovf .85s ease-in backwards}}"
        ".was{animation:keep 1s linear backwards}.was{opacity:0}"
        ".flash{opacity:0;animation:flash .5s ease-out}"
        ".float{opacity:0;animation:float 1.4s ease-out}"
        f".shine{{animation:shine 3.2s ease-in-out {T_XP + 2:.2f}s infinite both}}"
        ".lid{opacity:0;animation:lid 4.5s steps(1) 3s infinite}"
        ".bob{animation:bob 1s ease-in-out infinite}"
        ".dot{animation:dot 1.2s steps(1) infinite}"
        "@keyframes appear{from{opacity:0}}"
        "@keyframes slide{from{opacity:0;transform:translateX(-12px)}}"
        "@keyframes pop{from{transform:scale(0)}}"
        "@keyframes fill{from{transform:scaleX(0)}}"
        "@keyframes hide{to{opacity:0;visibility:hidden}}"
        "@keyframes blink{50%{opacity:0}}"
        "@keyframes ovf{from{opacity:1;transform:scaleX(0)}to{opacity:1;transform:scaleX(1)}}"
        "@keyframes keep{from,to{opacity:1}}"
        "@keyframes flash{from{opacity:.7}to{opacity:0}}"
        "@keyframes float{0%{opacity:0;transform:translateY(8px)}15%,75%{opacity:1;transform:translateY(0)}"
        "100%{opacity:0;transform:translateY(-10px)}}"
        "@keyframes shine{0%{transform:translateX(-60px)}60%,100%{transform:translateX(" + f"{bw + 20}px" + ")}}"
        "@keyframes lid{0%{opacity:0}94%{opacity:1}}"
        "@keyframes bob{50%{transform:translateX(3px)}}"
        "@keyframes dot{0%{opacity:0}35%{opacity:1}}"
        + "".join(keyframes)
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.boot,.cover,.shine{display:none}}"
    )
    content = (backdrop + (f"<defs>{''.join(defs)}</defs>" if defs else "")
               + "".join(body) + frame + corners + boot)
    items = ", ".join(n for n, _ in INVENTORY)
    desc = (f"Giorgi Rusishvili, level {lv if has_xp else '?'} {CLASS_NAME}: {ROLE}, focused on back-end, "
            f"databases and algorithms. Inventory: {items}. Main quest: {MAIN_QUEST.lower()}.")
    return svg_document(WIDTH, height, "Giorgi Rusishvili — character sheet", desc, style, content)


def main(out_dir: str, cf=None, lc=None, contrib=None, commits=None) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/character-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, cf, lc, contrib, commits))

