"""Dijkstra's algorithm run across a combined activity graph.

Each day blends GitHub contributions, Codeforces submissions and LeetCode
submissions, and is tinted by whichever source was busiest. Entering a day
costs 5 - activity level, so the shortest path from the
first day to today prefers busy days. Cells light up in the order Dijkstra
settles them, then the shortest path draws itself. The whole thing loops.
"""

from __future__ import annotations

import datetime as dt
import heapq
import json

from svgkit import FONT, THEMES, mono, svg_document, window

WIDTH = 900
CELL, GAP = 12, 3
PITCH = CELL + GAP
GRID_X, GRID_Y = 58, 96
PERIOD = 14.0          # seconds per loop
WAVE = (0.6, 5.2)      # when the frontier starts and reaches the farthest cell
PATH = (5.4, 7.0)      # when the shortest path draws
RESET = 8.4            # seconds after a cell lights up that it fades again
PATH_FADE = 12.6


def empty_year(today: dt.date) -> list[list[dict]]:
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    weeks, day = [], start
    while day <= today:
        week = []
        while len(week) < 7 and day <= today:
            week.append({"date": day.isoformat(), "count": 0, "level": 0})
            day += dt.timedelta(days=1)
        weeks.append(week)
    return weeks


SOURCES = (("gh", "grid", "GitHub"), ("cf", "cf", "Codeforces"), ("lc", "lc", "LeetCode"))


def combine(weeks, cf_daily: dict | None, lc_daily: dict | None):
    """Attach Codeforces/LeetCode counts to each day and recompute its level.

    Levels follow GitHub's idea: quartiles of the non-zero daily totals.
    """
    cf_daily, lc_daily = cf_daily or {}, lc_daily or {}
    days = [d for w in weeks for d in w]
    for d in days:
        d["gh"], d["cf"], d["lc"] = d["count"], cf_daily.get(d["date"], 0), lc_daily.get(d["date"], 0)
        d["total"] = d["gh"] + d["cf"] + d["lc"]
    if not cf_daily and not lc_daily:
        return weeks  # GitHub only: keep GitHub's own levels
    busy = sorted(d["total"] for d in days if d["total"])
    if busy:
        q = [busy[min(len(busy) - 1, int(len(busy) * f))] for f in (0.25, 0.5, 0.75)]
        for d in days:
            d["level"] = 0 if not d["total"] else 1 + sum(d["total"] > x for x in q)
    return weeks


def dominant(day) -> str:
    return max(SOURCES, key=lambda s: day.get(s[0], 0))[1] if day.get("total") else "grid"


def json_copy(value):
    return json.loads(json.dumps(value))


def solve(weeks):
    """Dijkstra on the grid. Returns distances, the path, and the source/target."""
    cells = {}
    for c, week in enumerate(weeks):
        for day in week:
            r = (dt.date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sunday = row 0
            cells[(c, r)] = day
    src = min(cells, key=lambda k: cells[k]["date"])
    dst = max(cells, key=lambda k: cells[k]["date"])
    dist, prev = {src: 0}, {}
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        c, r = u
        for v in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if v not in cells:
                continue
            nd = d + 5 - cells[v]["level"]
            if nd < dist.get(v, 1 << 30):
                dist[v], prev[v] = nd, u
                heapq.heappush(heap, (nd, v))
    path, node = [dst], dst
    while node != src:
        node = prev[node]
        path.append(node)
    return cells, dist, path[::-1], src, dst


def centre(cell):
    c, r = cell
    return GRID_X + c * PITCH + CELL / 2, GRID_Y + r * PITCH + CELL / 2


def build(theme: str, data: dict | None, cf_daily=None, lc_daily=None) -> str:
    t = THEMES[theme]
    weeks = combine(json_copy(data["weeks"] if data else empty_year(dt.date.today())), cf_daily, lc_daily)
    cells, dist, path, src, dst = solve(weeks)
    height = GRID_Y + 7 * PITCH + 70

    far = max(dist.values()) or 1
    body = [window(WIDTH, height, t, "dijkstra — github + codeforces + leetcode activity")]
    first, last = cells[src]["date"], cells[dst]["date"]
    body.append(mono(22, 62, [("$ ", "pr"), ("./dijkstra ", ""), ("--from ", "muted"), (first, "num"),
                              (" --to ", "muted"), (last, "num"), (" --cost ", "muted"), ('"5 - activity"', "str")], 14))

    # month labels and weekday labels
    seen = set()
    for c, week in enumerate(weeks):
        d = dt.date.fromisoformat(week[0]["date"])
        if d.day <= 7 and d.month not in seen and c < len(weeks) - 2:
            seen.add(d.month)
            body.append(mono(GRID_X + c * PITCH, GRID_Y - 8, d.strftime("%b"), 11, "muted"))
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append(mono(22, GRID_Y + r * PITCH + 10, name, 11, "muted"))

    rects, overlays = [], []
    for (c, r), day in sorted(cells.items()):
        x, y = GRID_X + c * PITCH, GRID_Y + r * PITCH
        rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{t[dominant(day)][day["level"]]}"/>')
        delay = WAVE[0] + dist[(c, r)] / far * (WAVE[1] - WAVE[0])
        overlays.append(f'<rect class="v" style="animation-delay:{delay:.2f}s" x="{x}" y="{y}" '
                        f'width="{CELL}" height="{CELL}" rx="2"/>')
    body.append(f'<g>{"".join(rects)}</g><g>{"".join(overlays)}</g>')

    # shortest path
    pts = [centre(p) for p in path]
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    body.append(f'<path class="p" d="{d}" pathLength="1000"/>')
    for node, label in ((src, "src"), (dst, "dst")):
        x, y = centre(node)
        body.append(f'<circle class="end" cx="{x:.1f}" cy="{y:.1f}" r="4.5"/>')

    cost = dist[dst]
    stats = [("settled ", "muted"), (str(len(cells)), "num"), (" nodes", "muted"),
             ("  ·  shortest path ", "muted"), (str(len(path) - 1), "num"), (" steps", "muted"),
             ("  ·  cost ", "muted"), (str(cost), "num")]
    body.append(mono(22, height - 22, stats, 13))

    # legend: one swatch and yearly total per source, right-aligned
    days = [d for w in weeks for d in w]
    items = [(key, f"{sum(d.get(src, 0) for d in days)} {name}") for src, key, name in SOURCES]
    x = WIDTH - 22 - sum(len(label) * 7.8 + 32 for _, label in items) + 14
    for key, label in items:
        body.append(f'<rect x="{x:.1f}" y="{height - 32}" width="11" height="11" rx="2" fill="{t[key][3]}"/>')
        body.append(mono(x + 17, height - 22, label, 13, "muted"))
        x += len(label) * 7.8 + 32

    p = lambda s: f"{s / PERIOD * 100:.2f}%"  # noqa: E731  (seconds -> keyframe %)
    style = (
        f"text{{font-family:{FONT};font-size:14px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.num{{fill:{t['number']}}}.str{{fill:{t['string']}}}"
        f".muted{{fill:{t['muted']}}}"
        f".v{{fill:{t['visit']};opacity:0;animation:v {PERIOD}s linear infinite both}}"
        f"@keyframes v{{0%{{opacity:0;fill:{t['flash']}}}{p(0.12)}{{opacity:.95;fill:{t['flash']}}}"
        f"{p(0.7)}{{opacity:.5;fill:{t['visit']}}}{p(RESET)}{{opacity:.5;fill:{t['visit']}}}"
        f"{p(RESET + 0.6)}{{opacity:0}}100%{{opacity:0}}}}"
        f".p{{fill:none;stroke:{t['path']};stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round;"
        f"stroke-dasharray:1000;stroke-dashoffset:0;animation:p {PERIOD}s linear infinite both}}"
        f"@keyframes p{{0%,{p(PATH[0])}{{stroke-dashoffset:1000;opacity:1}}"
        f"{p(PATH[1])}{{stroke-dashoffset:0;opacity:1}}{p(PATH_FADE)}{{stroke-dashoffset:0;opacity:1}}"
        f"{p(PATH_FADE + 0.8)},100%{{stroke-dashoffset:0;opacity:0}}}}"
        f".end{{fill:{t['path']};stroke:{t['bg']};stroke-width:2}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    desc = (f"Dijkstra's shortest path across my combined GitHub, Codeforces and LeetCode activity from {first} to {last}: "
            f"{len(path) - 1} steps, total cost {cost}.")
    return svg_document(WIDTH, height, "Dijkstra on my activity graph", desc, style, "".join(body))


def main(out_dir: str, data, cf_daily=None, lc_daily=None) -> None:
    for theme in THEMES:
        with open(f"{out_dir}/dijkstra-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, data, cf_daily, lc_daily))
