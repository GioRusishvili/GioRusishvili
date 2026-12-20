"""Rebuild every profile SVG in assets/.

    python scripts/build.py            # live data (falls back to data/*.json)
    python scripts/build.py --sample   # made-up data, for trying out designs
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import character  # noqa: E402
import dijkstra  # noqa: E402
import judge  # noqa: E402
import rating  # noqa: E402
import sources  # noqa: E402


def main() -> None:
    args = sys.argv[1:]
    sample = "--sample" in args
    out = next((a for a in args if not a.startswith("--")),
               os.path.join(os.path.dirname(__file__), "..", "assets"))
    os.makedirs(out, exist_ok=True)

    if sample:
        data = sources.sample()
        cf, lc, contrib = data["codeforces"], data["leetcode"], data["contributions"]
        lc_daily, commits = data["leetcode_calendar"], data["commits"]
    else:
        cf, lc, contrib = sources.codeforces(), sources.leetcode(), sources.contributions()
        lc_daily, commits = sources.leetcode_calendar(), sources.commits()

    character.main(out, cf, lc, contrib, commits)
    judge.main(out, cf, lc)
    rating.main(out, cf)
    dijkstra.main(out, contrib, (cf or {}).get("daily"), lc_daily)
    print(f"wrote SVGs to {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
