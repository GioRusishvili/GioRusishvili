"""The header: a psql session that types queries about Giorgi and prints results."""

from __future__ import annotations

import re

from svgkit import FONT, THEMES, mono, svg_document, window

SIZE = 14          # font size
CW = SIZE * 0.6    # character width
LH = 21            # line height
PAD_X = 22
TOP = 64           # baseline of the first line
WIDTH = 900
PROMPT = "github=# "
CPS = 38           # typing speed, characters per second

SQL_KEYWORDS = {
    "SELECT", "FROM", "WHERE", "ORDER", "BY", "DESC", "ASC", "AND", "LIMIT", "AS",
}


def table(headers, rows):
    """Format rows the way psql prints them: centred headers, left-aligned values."""
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    head = "|".join(f" {h:^{w}} " for h, w in zip(headers, widths)).rstrip()
    sep = "+".join("-" * (w + 2) for w in widths)
    body = ["|".join(f" {c:<{w}} " for c, w in zip(r, widths)).rstrip() for r in rows]
    n = len(rows)
    return [head, sep, *body, f"({n} row{'s' if n != 1 else ''})"]


# The session: each entry is a query and what psql prints back.
SESSION = [
    (
        "SELECT name, focus, based_in FROM developers WHERE handle = 'GioRusishvili';",
        table(["name", "focus", "based_in"],
              [["Giorgi", "back-end · databases · algorithms", "Tbilisi, GE"]]),
    ),
    (
        "SELECT category, tools FROM stack ORDER BY love DESC;",
        table(["category", "tools"], [
            ["languages", "C, C++, TypeScript, SQL"],
            ["back-end", "Next.js, Prisma, PostgreSQL, SQL Server"],
            ["infra", "Docker, Linux"],
        ]),
    ),
    (
        "SELECT project, status FROM now_building;",
        table(["project", "status"],
              [["developer analytics platform", "in progress"]]),
    ),
]


def highlight(sql: str):
    """Split a query into (text, css class) pieces for syntax colouring."""
    out = []
    for tok in re.findall(r"'[^']*'|\w+|\s+|[^\w\s]", sql):
        if tok.startswith("'"):
            out.append((tok, "str"))
        elif tok.upper() in SQL_KEYWORDS:
            out.append((tok, "kw"))
        elif re.fullmatch(r"\d+", tok):
            out.append((tok, "num"))
        else:
            out.append((tok, ""))
    return out


def result_classes(line: str):
    if line.startswith("("):
        return [(line, "muted")]
    if set(line) <= set("-+ "):
        return [(line, "faint")]
    # colour the column separators
    pieces = []
    for i, part in enumerate(line.split("|")):
        if i:
            pieces.append(("|", "faint"))
        pieces.append((part, ""))
    return pieces


def build(theme: str) -> str:
    t = THEMES[theme]
    lines_total = sum(1 + len(rows) + 1 for _, rows in SESSION) + 1
    height = TOP + (lines_total - 1) * LH + 26

    keyframes = []
    body = []
    clock = 0.5
    y = TOP
    for qi, (query, rows) in enumerate(SESSION):
        n = len(query)
        start = clock
        type_dur = n / CPS
        typed_at = start + 0.45 + type_dur
        out_at = typed_at + 0.35
        x0 = PAD_X + len(PROMPT) * CW
        w = n * CW

        keyframes.append(
            f"@keyframes ty{qi}{{from{{transform:translateX(0)}}to{{transform:translateX({w:.1f}px)}}}}"
        )
        body.append(f'<g class="ln" style="animation-delay:{start:.2f}s">')
        body.append(mono(PAD_X, y, [(PROMPT, "pr")] + highlight(query), SIZE))
        body.append(
            f'<g class="cover" style="animation:ty{qi} {type_dur:.2f}s steps({n + 1},jump-none) {start + 0.45:.2f}s both">'
            f'<rect x="{x0:.1f}" y="{y - SIZE:.1f}" width="{w + CW + 2:.1f}" height="{LH}" fill="{t["bg"]}"/>'
            f'<rect class="cur" x="{x0:.1f}" y="{y - SIZE + 1:.1f}" width="{CW:.1f}" height="{SIZE + 3}" '
            f'style="animation-delay:{out_at:.2f}s"/></g>'
        )
        body.append("</g>")
        y += LH
        for ri, row in enumerate(rows):
            body.append(
                f'<g class="ln" style="animation-delay:{out_at + ri * 0.06:.2f}s">'
                + mono(PAD_X, y, result_classes(row), SIZE)
                + "</g>"
            )
            y += LH
        y += LH  # blank line between queries
        clock = out_at + len(rows) * 0.06 + 0.7

    # the final prompt with a blinking cursor
    x0 = PAD_X + len(PROMPT) * CW
    body.append(
        f'<g class="ln" style="animation-delay:{clock:.2f}s">'
        + mono(PAD_X, y, [(PROMPT, "pr")], SIZE)
        + f'<rect class="blink" x="{x0:.1f}" y="{y - SIZE + 1:.1f}" width="{CW:.1f}" height="{SIZE + 3}"/></g>'
    )

    style = (
        f"text{{font-family:{FONT};font-size:{SIZE}px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.kw{{fill:{t['keyword']};font-weight:700}}"
        f".str{{fill:{t['string']}}}.num{{fill:{t['number']}}}"
        f".muted{{fill:{t['muted']}}}.faint{{fill:{t['faint']}}}"
        f".cur,.blink{{fill:{t['cursor']}}}"
        ".ln{animation:appear .01s linear both}"
        ".cur{animation:hide .01s linear both}"
        ".blink{animation:blink 1.1s steps(1) infinite}"
        "@keyframes appear{from{opacity:0}to{opacity:1}}"
        "@keyframes hide{from{opacity:1}to{opacity:0}}"
        "@keyframes blink{0%{opacity:1}50%{opacity:0}}"
        + "".join(keyframes)
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.cover{display:none}}"
    )
    # the typing covers slide past the right edge, so redraw the border on top
    border = (f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" '
              f'fill="none" stroke="{t["border"]}"/>')
    content = window(WIDTH, height, t, "psql — giorgi@github: ~") + "".join(body) + border
    desc = " ".join(
        f"Query: {q} Result: {' '.join(r.strip() for r in rows)}" for q, rows in SESSION
    )
    return svg_document(WIDTH, height, "Giorgi Rusishvili — a psql session", desc, style, content)


def main(out_dir: str) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/terminal-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme))


if __name__ == "__main__":
    import sys

    main(sys.argv[1] if len(sys.argv) > 1 else "assets")
