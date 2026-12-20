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


def _utc_date(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).date().isoformat()


# --- Codeforces -------------------------------------------------------------

def _codeforces():
    base = "https://codeforces.com/api"
    info = _request(f"{base}/user.info?handles={CODEFORCES_HANDLE}")["result"][0]
    subs = _request(f"{base}/user.status?handle={CODEFORCES_HANDLE}")["result"]
    accepted = [s for s in subs if s.get("verdict") == "OK"]
    solved = {(s["problem"].get("contestId"), s["problem"].get("index")) for s in accepted}
    last = accepted[0] if accepted else None  # the API lists newest first
    history = _request(f"{base}/user.rating?handle={CODEFORCES_HANDLE}")["result"]
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=400)).timestamp()
    daily: dict[str, int] = {}
    for s in subs:
        if s["creationTimeSeconds"] >= cutoff:
            day = _utc_date(s["creationTimeSeconds"])
            daily[day] = daily.get(day, 0) + 1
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
        "history": [
            {"contest": h["contestName"], "date": _utc_date(h["ratingUpdateTimeSeconds"]),
             "old": h["oldRating"], "rating": h["newRating"], "rank": h["rank"]}
            for h in history
        ],
        "daily": dict(sorted(daily.items())),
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


def _leetcode_calendar():
    """Submissions per day over this year and last, as {"YYYY-MM-DD": count}."""
    year = dt.date.today().year
    query = ("query($u: String!) { matchedUser(username: $u) {"
             f" this: userCalendar(year: {year}) {{ submissionCalendar }}"
             f" last: userCalendar(year: {year - 1}) {{ submissionCalendar }} }} }}")
    user = _request(
        "https://leetcode.com/graphql",
        {"query": query, "variables": {"u": LEETCODE_USER}},
        {"Referer": "https://leetcode.com"},
    )["data"]["matchedUser"]
    daily: dict[str, int] = {}
    for key in ("last", "this"):
        for ts, count in json.loads((user.get(key) or {}).get("submissionCalendar") or "{}").items():
            day = _utc_date(int(ts))
            daily[day] = daily.get(day, 0) + int(count)
    return dict(sorted(daily.items()))


def leetcode_calendar():
    return _cached("leetcode_calendar", _leetcode_calendar)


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


# --- Recent commits, for the terminal's LISTEN notifications ----------------

def _commit_title(message: str) -> str | None:
    """A one-line title; for a PR merge, the PR's title from the merge body."""
    lines = [ln.strip() for ln in message.splitlines() if ln.strip()]
    if not lines:
        return None
    if lines[0].startswith("Merge pull request"):
        return lines[1] if len(lines) > 1 else None
    if lines[0].startswith("Merge ") or lines[0] == "Refresh profile stats":
        return None
    return lines[0]


def _commits():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    auth = {"Authorization": f"bearer {token}"} if token else {}
    api = "https://api.github.com"
    repos = _request(f"{api}/users/{GITHUB_USER}/repos?sort=pushed&per_page=6&type=owner", headers=auth)
    found = []
    for repo in repos:
        if repo.get("fork"):
            continue
        commits = _request(f"{api}/repos/{repo['full_name']}/commits?author={GITHUB_USER}&per_page=6", headers=auth)
        for c in commits:
            title = _commit_title(c["commit"]["message"])
            if title:
                found.append({"repo": repo["name"], "message": title, "date": c["commit"]["author"]["date"]})
    found.sort(key=lambda c: c["date"], reverse=True)
    return found[:3]


def commits():
    return _cached("commits", _commits)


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
    days = [d["date"] for w in weeks for d in w]
    cf_daily = {d: rng.randint(1, 6) for d in days if rng.random() < 0.18}
    lc_daily = {d: rng.randint(1, 4) for d in days if rng.random() < 0.25}
    history, rating = [], 0
    for i, delta in enumerate([380, 320, 190, 120, -60, 90, 140, -40, 85, 120, 60, -35, 110]):
        old, rating = rating, rating + delta
        day = (today - dt.timedelta(days=360 - i * 27)).isoformat()
        history.append({"contest": f"Codeforces Round {880 + i * 9} (Div. {3 if i % 3 else 2})",
                        "date": day, "old": old, "rating": rating, "rank": 4000 - i * 150})
    return {
        "commits": [
            {"repo": "dev-analytics", "message": "add Redis cache for repo stats", "date": "2026-12-14T18:02:11Z"},
            {"repo": "GioRusishvili", "message": "Add rating chart and combined activity graph", "date": "2026-12-13T21:40:00Z"},
        ],
        "leetcode_calendar": lc_daily,
        "codeforces": {
            "history": history, "daily": cf_daily,
            "handle": "GioRuso", "rating": 1480, "max_rating": 1480, "rank": "pupil",
            "max_rank": "pupil", "solved": 318,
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
