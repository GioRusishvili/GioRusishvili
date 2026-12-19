"""Algorithm of the day: one of several animated algorithms, picked by the date.

Every animated element gets its own keyframes on one shared loop, so the
scene resets cleanly while it is faded out between loops. Without motion
(prefers-reduced-motion) each scene shows its final state.
"""

from __future__ import annotations

import datetime as dt
import random
from collections import deque

from svgkit import FONT, THEMES, keyframes, mono, svg_document, window

WIDTH, HEIGHT = 900, 300
TOP, BOTTOM = 88, 252
START = 0.8   # seconds before the algorithm begins
HOLD = 2.6    # seconds the finished state stays before the loop restarts


class Scene:
    """Collects SVG elements and their per-element keyframes."""

    def __init__(self):
        self.body: list[str] = []
        self.css: list[str] = []
        self.n = 0
        self.period = 10.0

    def anim(self, stops) -> str:
        """Register keyframes; returns a placeholder replaced once the period is known."""
        self.n += 1
        name = f"k{self.n}"
        self.css.append((name, stops))
        return f'style="animation:{name} @P@s linear infinite"'

    def render(self) -> tuple[str, str]:
        p = self.period
        body = "".join(self.body).replace("@P@", f"{p:.2f}")
        css = "".join(keyframes(name, p, stops) for name, stops in self.css)
        return body, css


# --- quicksort ----------------------------------------------------------------

def quicksort(rng: random.Random, t: dict, sc: Scene):
    n = 24
    arr = list(range(1, n + 1))
    rng.shuffle(arr)
    initial = arr[:]
    events = []  # ("pivot", value) or ("swap", i, j)

    def partition(lo, hi):
        events.append(("pivot", arr[hi]))
        i = lo
        for j in range(lo, hi):
            if arr[j] < arr[hi]:
                if i != j:
                    events.append(("swap", i, j))
                    arr[i], arr[j] = arr[j], arr[i]
                i += 1
        if i != hi:
            events.append(("swap", i, hi))
        arr[i], arr[hi] = arr[hi], arr[i]
        events.append(("placed", arr[i]))
        return i

    stack = [(0, n - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo < hi:
            p = partition(lo, hi)
            stack += [(p + 1, hi), (lo, p - 1)]

    moves = sum(e[0] == "swap" for e in events)
    dt_ = max(0.1, min(0.28, 7.0 / max(1, moves)))
    pitch, bw = 34, 26
    x0 = (WIDTH - n * pitch) / 2 + (pitch - bw) / 2
    unit = (BOTTOM - 12 - TOP) / n

    pos = {v: i for i, v in enumerate(initial)}
    tf = {v: [(0, f"transform:translateX({(pos[v] - (v - 1)) * pitch}px)")] for v in initial}
    fill = {v: [(0, f"fill:{t['accent']}")] for v in initial}
    order = initial[:]
    clock = START

    def paint(v, at, colour, back=None):
        """Switch a bar's colour at `at`, holding the old one until then."""
        prev = fill[v][-1][1]
        fill[v].append((at - 0.01, prev))
        fill[v].append((at, f"fill:{colour}"))
        if back:
            fill[v].append((at + back[1], f"fill:{back[0]}"))

    for e in events:
        if e[0] == "pivot":
            paint(e[1], clock, t["path"])
        elif e[0] == "placed":
            paint(e[1], clock + 0.01, t["path"], (t["faint"], 0.25))
        else:
            _, i, j = e
            a, b = order[i], order[j]
            for v, frm, to in ((a, i, j), (b, j, i)):
                tf[v] += [(clock, f"transform:translateX({(frm - (v - 1)) * pitch}px)"),
                          (clock + dt_ * 0.8, f"transform:translateX({(to - (v - 1)) * pitch}px)")]
                if fill[v][-1][1] != f"fill:{t['path']}":
                    paint(v, clock, t["flash"], (t["accent"], dt_))
            order[i], order[j] = b, a
            clock += dt_
    clock += 0.3
    for v in range(1, n + 1):  # the "is it sorted?" sweep
        paint(v, clock + (v - 1) * 0.04, t["ok"])
    done = clock + n * 0.04
    for v in range(1, n + 1):
        h = v * unit
        x = x0 + (v - 1) * pitch
        sc.body.append(f'<rect x="{x:.1f}" y="{BOTTOM - 12 - h:.1f}" width="{bw}" height="{h:.1f}" rx="3" '
                       f'fill="{t["ok"]}" {sc.anim(tf[v] + fill[v])}/>')
    return done, "quicksort", f"Lomuto partition · {moves} swaps · O(n log n) on average"


# --- BFS through a maze -----------------------------------------------------------

def visit_stops(at: float, t: dict):
    flash, visit = t["flash"], t["visit"]
    return [(0, "opacity:0"), (at, f"opacity:0;fill:{flash}"), (at + 0.08, f"opacity:1;fill:{flash}"),
            (at + 0.6, f"opacity:.45;fill:{visit}")]


def bfs_maze(rng: random.Random, t: dict, sc: Scene):
    mc, mr = 27, 5
    cols, rows = mc * 2 + 1, mr * 2 + 1
    open_ = set()
    stack, seen = [(0, 0)], {(0, 0)}
    open_.add((1, 1))
    while stack:
        cx, cy = stack[-1]
        nbrs = [(cx + dx, cy + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= cx + dx < mc and 0 <= cy + dy < mr and (cx + dx, cy + dy) not in seen]
        if not nbrs:
            stack.pop()
            continue
        nx, ny = rng.choice(nbrs)
        seen.add((nx, ny))
        open_.add((2 * nx + 1, 2 * ny + 1))
        open_.add((cx + nx + 1, cy + ny + 1))
        stack.append((nx, ny))
    # knock out a few extra walls so there is more than one route
    walls = [(x, y) for x in range(1, cols - 1) for y in range(1, rows - 1)
             if (x, y) not in open_ and (x % 2) != (y % 2)]
    for w in rng.sample(walls, len(walls) // 10):
        open_.add(w)

    src, dst = (1, 1), (cols - 2, rows - 2)
    dist, prev, q = {src: 0}, {}, deque([src])
    while q:
        u = q.popleft()
        for v in ((u[0] + 1, u[1]), (u[0] - 1, u[1]), (u[0], u[1] + 1), (u[0], u[1] - 1)):
            if v in open_ and v not in dist:
                dist[v], prev[v] = dist[u] + 1, u
                q.append(v)
    path, node = [dst], dst
    while node != src:
        node = prev[node]
        path.append(node)
    path.reverse()

    size = 15
    ox, oy = (WIDTH - cols * size) / 2, TOP + 2
    wave = 4.2
    far = max(dist.values())
    sc.body.append(f'<rect x="{ox}" y="{oy}" width="{cols * size}" height="{rows * size}" rx="3" fill="{t["border"]}"/>')
    for (x, y) in sorted(open_):
        sc.body.append(f'<rect x="{ox + x * size}" y="{oy + y * size}" width="{size}" height="{size}" fill="{t["bg"]}"/>')
    for (x, y), d in sorted(dist.items()):
        at = START + d / far * wave
        sc.body.append(f'<rect x="{ox + x * size}" y="{oy + y * size}" width="{size}" height="{size}" '
                       f'fill="{t["visit"]}" opacity="0" {sc.anim(visit_stops(at, t))}/>')
    pts = " L".join(f"{ox + (x + .5) * size:.1f} {oy + (y + .5) * size:.1f}" for x, y in path)
    p0 = START + wave + 0.2
    sc.body.append(f'<path d="M{pts}" fill="none" stroke="{t["path"]}" stroke-width="4" stroke-linecap="round" '
                   f'stroke-linejoin="round" pathLength="1000" stroke-dasharray="1000" '
                   f'{sc.anim([(0, "stroke-dashoffset:1000"), (p0, "stroke-dashoffset:1000"), (p0 + 1.4, "stroke-dashoffset:0")])}/>')
    for x, y in (src, dst):
        sc.body.append(f'<circle cx="{ox + (x + .5) * size:.1f}" cy="{oy + (y + .5) * size:.1f}" r="5" fill="{t["path"]}"/>')
    return p0 + 1.4, "breadth-first search", (
        f"{len(dist)} cells explored · shortest route {len(path) - 1} steps · O(V + E)")


# --- binary search ------------------------------------------------------------------

def binary_search(rng: random.Random, t: dict, sc: Scene):
    n = 32
    arr = sorted(rng.sample(range(1, 100), n))
    target_i = rng.randrange(n)
    target = arr[target_i]
    steps = []
    lo, hi = 0, n - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        steps.append((lo, hi, mid))
        if arr[mid] == target:
            break
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1

    pitch, bw = 26, 23
    x0 = (WIDTH - n * pitch) / 2
    by = TOP + 28
    step = 1.35
    cx = lambda i: x0 + i * pitch + bw / 2  # noqa: E731

    sc.body.append(mono(x0, TOP + 8, [("target = ", "muted"), (str(target), "num")], 14))
    for i, v in enumerate(arr):
        stops = [(0, "opacity:1")]
        fstops = [(0, f"fill:{t['panel']}")]
        for k, (l, h, m) in enumerate(steps):
            at = START + k * step
            if not (l <= i <= h):
                stops.append((at, "opacity:1"))
                stops.append((at + 0.3, "opacity:.25"))
                break
            if i == m:
                hit = k == len(steps) - 1
                fstops += [(at + .4, f"fill:{t['panel']}"), (at + .55, f"fill:{t['ok'] if hit else t['visit']}")]
                if not hit:
                    fstops.append((at + step, f"fill:{t['panel']}"))
        final_on = (i == target_i)
        sc.body.append(
            f'<g {sc.anim(stops)}><rect x="{x0 + i * pitch:.1f}" y="{by}" width="{bw}" height="30" rx="4" '
            f'stroke="{t["border"]}" fill="{t["ok"] if final_on else t["panel"]}" {sc.anim(fstops)}/>'
            + mono(cx(i) - (len(str(v)) * 7.2) / 2, by + 20, str(v), 12) + "</g>")
    # lo / mid / hi markers
    for label, idx, cls in (("lo", 0, "muted"), ("mid", 2, "num"), ("hi", 1, "muted")):
        first = steps[0][idx]
        last = steps[-1][idx]
        stops = [(0, f"transform:translateX({(first - last) * pitch}px)")]
        for k, s in enumerate(steps):
            at = START + k * step
            stops += [(at, f"transform:translateX({(s[idx] - last) * pitch}px)")]
            if k + 1 < len(steps):
                stops.append((at + step - 0.3, f"transform:translateX({(s[idx] - last) * pitch}px)"))
        y = by + 48 + (24 if label == "mid" else 0)
        sc.body.append(f'<g {sc.anim(stops)}>'
                       f'<path d="M{cx(last):.1f} {y - 12} l-5 7 h10z" class="{cls}"/>'
                       + mono(cx(last) - len(label) * 3.6, y + 10, label, 12, cls) + "</g>")
    # a running commentary, one line per comparison
    cy = BOTTOM - 4
    for k, (l, h, m) in enumerate(steps):
        at = START + k * step
        if arr[m] == target:
            text = [(f"a[{m}] = {arr[m]}", "num"), ("  → found it", "ok")]
            stops = [(0, "opacity:0"), (at + .5, "opacity:0"), (at + .6, "opacity:1")]
        else:
            go = f"lo = {m + 1}" if arr[m] < target else f"hi = {m - 1}"
            sign = "<" if arr[m] < target else ">"
            text = [(f"a[{m}] = {arr[m]} {sign} {target}", "num"), (f"  → {go}", "muted")]
            stops = [(0, "opacity:0"), (at + .5, "opacity:0"), (at + .6, "opacity:1"),
                     (at + step + .45, "opacity:1"), (at + step + .5, "opacity:0")]
        final = ' opacity="0"' if arr[m] != target else ""
        sc.body.append(f'<g{final} {sc.anim(stops)}>' + mono(x0, cy, text, 13) + "</g>")
    done = START + len(steps) * step
    return done, "binary search", f"found {target} at index {target_i} after {len(steps)} comparisons · O(log n)"


# --- sieve of Eratosthenes ------------------------------------------------------------

def sieve(rng: random.Random, t: dict, sc: Scene):
    hi = 121
    nums = list(range(2, hi + 1))
    cols = 20
    pw, ph = 40, 26
    x0 = (WIDTH - cols * pw) / 2
    when, kind = {}, {}
    clock = START
    composite = set()
    for p in range(2, int(hi ** 0.5) + 1):
        if p in composite:
            continue
        when[p], kind[p] = clock, "prime"
        clock += 0.35
        for m in range(p * p, hi + 1, p):
            if m not in composite:
                composite.add(m)
                when[m], kind[m] = clock, "comp"
                clock += 0.035
        clock += 0.25
    for v in nums:  # whatever is left is prime
        if v not in when:
            when[v], kind[v] = clock, "prime"
            clock += 0.02
    for idx, v in enumerate(nums):
        x, y = x0 + (idx % cols) * pw, TOP + 4 + (idx // cols) * ph
        at = when[v]
        if kind[v] == "prime":
            rect = [(0, f"fill:{t['panel']}"), (at, f"fill:{t['panel']}"), (at + .1, f"fill:{t['ok']}")]
            grp = [(0, "opacity:1")]
            fin, op = t["ok"], 1
        else:
            rect = [(0, f"fill:{t['panel']}"), (at, f"fill:{t['panel']}"), (at + .05, f"fill:{t['keyword']}"),
                    (at + .4, f"fill:{t['panel']}")]
            grp = [(0, "opacity:1"), (at + .05, "opacity:1"), (at + .4, "opacity:.22")]
            fin, op = t["panel"], .22
        sc.body.append(
            f'<g opacity="{op}" {sc.anim(grp)}><rect x="{x + 2}" y="{y}" width="{pw - 4}" height="{ph - 4}" rx="4" '
            f'fill="{fin}" {sc.anim(rect)}/>'
            + mono(x + pw / 2 - len(str(v)) * 3.9, y + 16, str(v), 13) + "</g>")
    primes = sum(1 for v in nums if kind[v] == "prime")
    return clock, "sieve of eratosthenes", f"{primes} primes up to {hi} · O(n log log n)"


# --- Kruskal's minimum spanning tree ------------------------------------------------

def kruskal(rng: random.Random, t: dict, sc: Scene):
    pts = []
    while len(pts) < 18:
        p = (rng.uniform(60, WIDTH - 60), rng.uniform(TOP + 10, BOTTOM - 10))
        if all((p[0] - q[0]) ** 2 + ((p[1] - q[1]) * 1.6) ** 2 > 75 ** 2 for q in pts):
            pts.append(p)
    n = len(pts)
    edges = sorted(((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2, i, j)
                   for i in range(n) for j in range(i + 1, n))
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    tried = []
    joined = {}
    kept = 0
    for _, i, j in edges:
        ri, rj = find(i), find(j)
        tried.append((i, j, ri != rj))
        if ri != rj:
            parent[ri] = rj
            kept += 1
            if kept == n - 1:
                break
    dt_ = max(0.09, min(0.3, 6.5 / len(tried)))
    clock = START
    for i, j, ok in tried:
        (x1, y1), (x2, y2) = pts[i], pts[j]
        at = clock
        if ok:
            stops = [(0, "opacity:0"), (at, f"opacity:0;stroke:{t['flash']}"), (at + .08, f"opacity:1;stroke:{t['flash']}"),
                     (at + .5, f"opacity:1;stroke:{t['path']}")]
            sc.body.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{t["path"]}" '
                           f'stroke-width="3" stroke-linecap="round" {sc.anim(stops)}/>')
            for v in (i, j):
                joined.setdefault(v, at)
        else:
            stops = [(0, "opacity:0"), (at, "opacity:0"), (at + .06, "opacity:.9"), (at + .45, "opacity:0")]
            sc.body.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{t["keyword"]}" '
                           f'stroke-width="2" stroke-dasharray="4 4" opacity="0" {sc.anim(stops)}/>')
        clock += dt_
    for v, (x, y) in enumerate(pts):
        at = joined.get(v, clock)
        stops = [(0, f"fill:{t['faint']}"), (at, f"fill:{t['faint']}"), (at + .1, f"fill:{t['accent']}")]
        sc.body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{t["accent"]}" stroke="{t["bg"]}" '
                       f'stroke-width="2" {sc.anim(stops)}/>')
    rejected = len(tried) - kept
    return clock + .5, "kruskal's minimum spanning tree", (
        f"kept {kept} edges · skipped {rejected} that would close a cycle · O(E log E)")


ALGORITHMS = [quicksort, bfs_maze, binary_search, sieve, kruskal]


def build(theme: str, day: dt.date) -> str:
    t = THEMES[theme]
    rng = random.Random(day.toordinal())
    algo = ALGORITHMS[day.toordinal() % len(ALGORITHMS)]
    sc = Scene()
    done, name, caption = algo(rng, t, sc)
    sc.period = done + HOLD
    body, css = sc.render()
    p = sc.period
    scene_fade = keyframes("scene", p, [(0, "opacity:0"), (0.35, "opacity:1"), (p - 0.6, "opacity:1"), (p, "opacity:0")])
    content = (
        window(WIDTH, HEIGHT, t, "algorithm of the day")
        + mono(22, 62, [("$ ", "pr"), ("./algo ", ""), ("--date ", "muted"), (day.isoformat(), "num"),
                        ("  # today: ", "muted"), (name, "str")], 14)
        + f'<g class="scene">{body}</g>'
        + mono(22, HEIGHT - 18, caption, 13, "muted")
    )
    style = (
        f"text{{font-family:{FONT};font-size:14px;fill:{t['text']}}}"
        f".pr{{fill:{t['prompt']};font-weight:700}}.num{{fill:{t['number']}}}.str{{fill:{t['string']}}}"
        f".muted{{fill:{t['muted']}}}.ok{{fill:{t['ok']}}}"
        f".scene{{animation:scene {p:.2f}s linear infinite}}"
        + scene_fade + css
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    desc = f"Algorithm of the day for {day.isoformat()}: {name}. {caption}."
    return svg_document(WIDTH, HEIGHT, f"Algorithm of the day: {name}", desc, style, content)


def main(out_dir: str, day: dt.date | None = None) -> None:
    day = day or dt.date.today()
    for theme in THEMES:
        with open(f"{out_dir}/algo-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(build(theme, day))
