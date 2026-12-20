"""The header: a psql session about Giorgi.

It mistypes a table name, describes `giorgi` as a table, counts solved
problems from live data, then LISTENs and receives recent commits as
asynchronous notifications.
"""

from __future__ import annotations

import re

from svgkit import FONT, THEMES, mono, svg_document, window

SIZE = 13          # font size
CW = SIZE * 0.6    # character width
LH = 19            # line height
PAD_X = 22
TOP = 62           # baseline of the first line
WIDTH = 900
MAXC = int((WIDTH - 2 * PAD_X) / CW)   # characters before the terminal wraps
PROMPT = "github=# "
CPS = 34           # typing speed, characters per second

SQL_KEYWORDS = {"SELECT", "FROM", "WHERE", "GROUP", "BY", "ROLLUP", "AS", "LISTEN", "ORDER", "DESC"}


def table(headers, rows, align=None, classes=None):
    """psql's aligned output as lines of (text, class) segments.

    Headers are centred; each column is left- or right-aligned ('<' / '>').
    """
    align = align or ["<"] * len(headers)
    classes = classes or [""] * len(headers)
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]

    def line(cells, aligns, cls):
        segs = []
        for i, (c, w, a) in enumerate(zip(cells, widths, aligns)):
            if i:
                segs.append(("|", "faint"))
            text = f" {c:{a}{w}} " if i < len(cells) - 1 else f" {c:{a}{w}}".rstrip() if c else ""
            segs.append((text, cls[i]))
        return segs

    out = [line(headers, ["^"] * len(headers), [""] * len(headers)),
           [("+".join("-" * (w + 2) for w in widths), "faint")]]
    out += [line(r, align, classes) for r in rows]
    return out, sum(widths) + 3 * len(widths) - 1


def highlight(cmd: str):
    """Colour a command: psql meta-commands and SQL keywords, strings, numbers."""
    if cmd.startswith("\\"):
        name, _, rest = cmd.partition(" ")
        return [(name, "kw"), (" " + rest if rest else "", "")]
    out = []
    for tok in re.findall(r"'[^']*'|\w+|\s+|[^\w\s]", cmd):
        if tok.startswith("'"):
            out.append((tok, "str"))
        elif tok.upper() in SQL_KEYWORDS:
            out.append((tok, "kw"))
        elif tok.isdigit():
            out.append((tok, "num"))
        else:
            out.append((tok, ""))
    return out


def wrap(segments, width=MAXC):
    """Wrap a line of segments at word boundaries, `width` characters per line.

    Words are found across segment borders, so a closing quote in another
    colour stays with the word before it.
    """
    chars = [(ch, cls) for text, cls in segments for ch in text]
    words, cur = [], []
    for ch, cls in chars:
        if cur and not ch.isspace() and cur[-1][0].isspace():
            words.append(cur)
            cur = []
        cur.append((ch, cls))
    if cur:
        words.append(cur)

    lines, line = [], []
    for word in words:
        visible = len("".join(c for c, _ in word).rstrip())
        if line and len(line) + visible > width:
            lines.append(line)
            line = []
        while len(word) > width:  # a single word longer than a line
            lines.append(word[:width])
            word = word[width:]
        line += word
    lines.append(line)

    def segs(line_chars):
        out = []
        for ch, cls in line_chars:
            if out and out[-1][1] == cls:
                out[-1] = (out[-1][0] + ch, cls)
            else:
                out.append((ch, cls))
        return out

    return [segs(ln) for ln in lines]


def session(cf: dict | None, lc: dict | None, commits: list | None):
    """The commands and what psql prints back: [(command, [output lines], pause)]."""
    steps = [("\\d giorgii", [[('Did not find any relation named "giorgii".', "err")]], 0.6)]

    rows, width = table(
        ["Column", "Type", "Collation", "Nullable", "Default"],
        [
            ["handle", "text", "", "not null", "'GioRusishvili'"],
            ["role", "text", "", "not null", "'CS student, Free University of Tbilisi'"],
            ["focus", "text[]", "", "not null", "'{back-end,databases,algorithms}'"],
            ["languages", "text[]", "", "", "'{C,C++,TypeScript,SQL}'"],
            ["databases", "text[]", "", "", "'{PostgreSQL,SQL Server}'"],
            ["stack", "text[]", "", "", "'{Next.js,Prisma,Docker,Linux}'"],
            ["building", "text", "", "", "'developer analytics platform'"],
            ["curiosity", "integer", "", "not null", "100"],
        ],
        classes=["", "id", "", "muted", "str"],
    )
    title = 'Table "public.giorgi"'
    describe = [[(f"{title:^{width}}".rstrip(), "")]] + rows + [
        [("Check constraints:", "")],
        [('    "always_learning" CHECK (curiosity > 0)', "")],
    ]
    steps.append(("\\d giorgi", describe, 0.9))

    cf_solved = (cf or {}).get("solved")
    lc_solved = ((lc or {}).get("solved") or {}).get("All")
    if cf_solved is not None or lc_solved is not None:
        data = [["codeforces", str(cf_solved or 0)], ["leetcode", str(lc_solved or 0)],
                ["", str((cf_solved or 0) + (lc_solved or 0))]]
        out, _ = table(["platform", "solved"], data, align=["<", ">"], classes=["", "num"])
        out.append([("(3 rows)", "muted")])
        steps.append(("SELECT platform, count(*) AS solved FROM problems GROUP BY ROLLUP (platform);", out, 0.9))

    notes = [[("LISTEN", "")]]
    for c in (commits or [])[:2]:
        notes.append([
            ('Asynchronous notification "commits" with payload "', "muted"),
            (f'{c["repo"]}: {c["message"]}', "str"),
            ('" received from server process with PID 4711.', "muted"),
        ])
    steps.append(("LISTEN commits;", notes, 0))
    return steps


def build(theme: str, cf=None, lc=None, commits=None) -> str:
    t = THEMES[theme]
    steps = session(cf, lc, commits)

    # lay out every line first so the window height is known
    lines = []  # (kind, step index, segments)
    for i, (cmd, out, _) in enumerate(steps):
        lines.append(("cmd", i, [(PROMPT, "pr")] + highlight(cmd)))
        for row in out:
            for piece in wrap(row):
                lines.append(("out", i, piece))
    lines.append(("end", len(steps), [(PROMPT, "pr")]))
    height = TOP + (len(lines) - 1) * LH + 26

    keyframes, body = [], []
    clock, y = 0.5, TOP
    out_index, last_out = 0, clock
    for idx, (kind, i, segs) in enumerate(lines):
        if kind == "cmd":
            cmd = steps[i][0]
            n = len(cmd)
            start = clock
            type_dur = n / CPS
            typed_at = start + 0.4 + type_dur
            x0 = PAD_X + len(PROMPT) * CW
            w = n * CW
            keyframes.append(f"@keyframes ty{i}{{from{{transform:translateX(0)}}to{{transform:translateX({w:.1f}px)}}}}")
            body.append(f'<g class="ln" style="animation-delay:{start:.2f}s">' + mono(PAD_X, y, segs, SIZE))
            body.append(
                f'<g class="cover" style="animation:ty{i} {type_dur:.2f}s steps({n + 1},jump-none) {start + 0.4:.2f}s both">'
                f'<rect x="{x0:.1f}" y="{y - SIZE - 1:.1f}" width="{w + CW + 2:.1f}" height="{LH}" fill="{t["bg"]}"/>'
                f'<rect class="cur" x="{x0:.1f}" y="{y - SIZE + 1:.1f}" width="{CW:.1f}" height="{SIZE + 3}" '
                f'style="animation-delay:{typed_at + 0.3:.2f}s"/></g></g>'
            )
            clock = typed_at + 0.3
            out_index = 0
        elif kind == "out":
            # notifications trickle in; everything else prints at once
            is_note = steps[i][0].startswith("LISTEN") and out_index > 0
            at = clock + (out_index * 0.035 if not is_note else 0.9 * ((out_index + 1) // 2))
            body.append(f'<g class="ln" style="animation-delay:{at:.2f}s">' + mono(PAD_X, y, segs, SIZE) + "</g>")
            out_index += 1
            last_out = at
        else:
            x0 = PAD_X + len(PROMPT) * CW
            body.append(
                f'<g class="ln" style="animation-delay:{clock:.2f}s">' + mono(PAD_X, y, segs, SIZE)
                + f'<rect class="blink" x="{x0:.1f}" y="{y - SIZE + 1:.1f}" width="{CW:.1f}" height="{SIZE + 3}"/></g>'
            )
        y += LH
        # after a step's last output line, wait its pause before the next prompt
        if kind == "out" and (idx + 1 == len(lines) or lines[idx + 1][0] != "out"):
            clock = last_out + 0.25 + steps[i][2]

    border = (f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" '
              f'fill="none" stroke="{t["border"]}"/>')
    style = (
        f"text{{font-family:{FONT};font-size:{SIZE}px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.kw{{fill:{t['keyword']};font-weight:700}}"
        f".str{{fill:{t['string']}}}.num{{fill:{t['number']}}}.id{{fill:{t['ident']}}}"
        f".err{{fill:{t['keyword']}}}.muted{{fill:{t['muted']}}}.faint{{fill:{t['faint']}}}"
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
    content = window(WIDTH, height, t, "psql — giorgi@github: ~") + "".join(body) + border
    desc = ("Giorgi Rusishvili: CS student at the Free University of Tbilisi, focused on back-end, "
            "databases and algorithms. Languages: C, C++, TypeScript, SQL. Databases: PostgreSQL, SQL Server. "
            "Stack: Next.js, Prisma, Docker, Linux. Building a developer analytics platform.")
    return svg_document(WIDTH, height, "Giorgi Rusishvili — a psql session", desc, style, content)


def main(out_dir: str, cf=None, lc=None, commits=None) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/terminal-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, cf, lc, commits))
