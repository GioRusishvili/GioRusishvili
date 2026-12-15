"""Fetch live data for the profile, falling back to the last good copy.

Every source is cached in data/*.json. If an API is down or rate-limited,
the previous values are reused so the README never shows broken numbers.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import random
import urllib.request

UA = "profile-readme-builder"
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

CODEFORCES_HANDLE = os.environ.get("CODEFORCES_HANDLE", "GioRuso")
LEETCODE_USER = os.environ.get("LEETCODE_USER", "GioKuna")
GITHUB_USER = os.environ.get("GITHUB_USER", "GioRusishvili")


def _request(url: str, payload: dict | None = None, headers: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _cached(name: str, fetch):
    """Run fetch(); on success save it, on failure return the saved copy (or None)."""
    path = os.path.join(DATA_DIR, f"{name}.json")
    try:
        value = fetch()
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=1, ensure_ascii=False)
            f.write("\n")
        return value
    except Exception as exc:  # network errors, API changes, rate limits
        print(f"[{name}] fetch failed ({exc}); using cached data")
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return None


# --- Codeforces -------------------------------------------------------------

def _codeforces():
    base = "https://codeforces.com/api"
    info = _request(f"{base}/user.info?handles={CODEFORCES_HANDLE}")["result"][0]
    subs = _request(f"{base}/user.status?handle={CODEFORCES_HANDLE}")["result"]
    accepted = [s for s in subs if s.get("verdict") == "OK"]
    solved = {(s["problem"].get("contestId"), s["problem"].get("index")) for s in accepted}
    last = accepted[0] if accepted else None  # the API lists newest first
    return {
        "handle": info["handle"],
        "rating": info.get("rating"),
        "max_rating": info.get("maxRating"),
        "rank": info.get("rank", "unrated"),
        "max_rank": info.get("maxRank"),
        "solved": len(solved),
        "last_accepted": None if last is None else {
            "id": last["id"],
            "problem": f'{last["problem"].get("contestId", "")}{last["problem"].get("index", "")}',
            "name": last["problem"].get("name", ""),
            "language": last.get("programmingLanguage", ""),
            "tests": last.get("passedTestCount", 0),
            "time_ms": last.get("timeConsumedMillis", 0),
            "memory_kb": last.get("memoryConsumedBytes", 0) // 1024,
        },
    }


def codeforces():
    return _cached("codeforces", _codeforces)


# --- LeetCode ---------------------------------------------------------------

LEETCODE_QUERY = """
query($u: String!) {
  allQuestionsCount { difficulty count }
  matchedUser(username: $u) {
    submitStatsGlobal { acSubmissionNum { difficulty count } }
  }
}
"""


def _leetcode():
    data = _request(
        "https://leetcode.com/graphql",
        {"query": LEETCODE_QUERY, "variables": {"u": LEETCODE_USER}},
        {"Referer": "https://leetcode.com"},
    )["data"]
    totals = {d["difficulty"]: d["count"] for d in data["allQuestionsCount"]}
    solved = {d["difficulty"]: d["count"] for d in data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    return {
        "user": LEETCODE_USER,
        "solved": {k: solved.get(k, 0) for k in ("All", "Easy", "Medium", "Hard")},
        "total": {k: totals.get(k, 0) for k in ("All", "Easy", "Medium", "Hard")},
    }


def leetcode():
    return _cached("leetcode", _leetcode)


# --- GitHub contributions ----------------------------------------------------

GITHUB_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def _contributions():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("no GH_TOKEN set")
    cal = _request(
        "https://api.github.com/graphql",
        {"query": GITHUB_QUERY, "variables": {"login": GITHUB_USER}},
        {"Authorization": f"bearer {token}"},
    )["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [{"date": d["date"], "count": d["contributionCount"], "level": LEVELS.get(d["contributionLevel"], 0)}
         for d in w["contributionDays"]]
        for w in cal["weeks"]
    ]
    return {"total": cal["totalContributions"], "weeks": weeks}


def contributions():
    return _cached("contributions", _contributions)


# --- Sample data, for previews only (never committed) ------------------------

def sample():
    rng = random.Random(7)
    today = dt.date(2026, 12, 15)
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    weeks, day = [], start
    while day <= today:
        week = []
        for _ in range(7):
            if day > today:
                break
            level = rng.choices(range(5), weights=[40, 25, 18, 10, 7])[0]
            week.append({"date": day.isoformat(), "count": level * 3, "level": level})
            day += dt.timedelta(days=1)
        weeks.append(week)
    return {
        "codeforces": {
            "handle": "GioRuso", "rating": 1487, "max_rating": 1532, "rank": "specialist",
            "max_rank": "specialist", "solved": 318,
            "last_accepted": {"id": 299112233, "problem": "2049D", "name": "Shift + Esc",
                              "language": "C++20 (GCC 13-64)", "tests": 47, "time_ms": 140, "memory_kb": 3900},
        },
        "leetcode": {
            "user": "GioKuna",
            "solved": {"All": 412, "Easy": 151, "Medium": 213, "Hard": 48},
            "total": {"All": 3380, "Easy": 860, "Medium": 1770, "Hard": 750},
        },
        "contributions": {"total": sum(d["count"] for w in weeks for d in w), "weeks": weeks},
    }
