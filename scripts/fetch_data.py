#!/usr/bin/env python3
"""Refresh data/profile.json from public GitHub pages and the public REST API.

Standard library only. No token is needed. If GITHUB_TOKEN is set it is sent to
api.github.com only, purely to raise the rate limit. Any inconsistency raises an
error before the file is written, so the last good snapshot is kept.
"""
import datetime as dt
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "profile.json"
USER = "shantanudwivedi1"
API = "https://api.github.com"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-refresh"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API + "/"):
        # "unredirected": the token is never forwarded if the API redirects.
        req.add_unredirected_header("Authorization", f"Bearer {token}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            if attempt == 2 or (code is not None and code < 500 and code != 429):
                raise
            time.sleep(3 * (attempt + 1))


def api(path):
    return json.loads(get(API + path))


def parse_calendar(html):
    """Return ({date: (count, level)}, headline total) from GitHub's public calendar."""
    cells = re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)" data-level="([0-4])"', html)
    tips = dict(re.findall(r'<tool-tip[^>]* for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html))
    days = {}
    for date, cid, level in cells:
        m = re.match(r"(No|[\d,]+) contributions? on ", tips.get(cid, ""))
        if not m:
            raise ValueError(f"Unrecognised calendar entry for {date}; GitHub's markup may have changed")
        days[date] = (0 if m[1] == "No" else int(m[1].replace(",", "")), int(level))
    head = re.search(r"([\d,]+)\s+contributions?\s+in\s", html)
    if not days or not head:
        raise ValueError("Contribution calendar not found; GitHub's markup may have changed")
    total = int(head[1].replace(",", ""))
    if total != sum(c for c, _ in days.values()):
        raise ValueError("Calendar days do not add up to GitHub's own total")
    return days, total


def streaks(counts, today):
    """Current and longest run of consecutive active days, as {days, start, end}."""
    one = dt.timedelta(days=1)
    runs = []
    for d in sorted(dt.date.fromisoformat(k) for k, v in counts.items() if v):
        if runs and d - runs[-1][1] == one:
            runs[-1][1] = d
        else:
            runs.append([d, d])
    pack = lambda r: {"days": (r[1] - r[0]).days + 1, "start": r[0].isoformat(), "end": r[1].isoformat()}
    none = {"days": 0, "start": None, "end": None}
    # A streak is still alive if today has no contribution *yet*.
    current = pack(runs[-1]) if runs and today - runs[-1][1] <= one else none
    longest = max((pack(r) for r in runs), key=lambda r: (r["days"], r["end"]), default=none)
    return current, longest


def search_total(kind, q):
    r = api(f"/search/{kind}?per_page=1&q=" + urllib.parse.quote(q))
    if r.get("incomplete_results"):
        raise ValueError(f"GitHub returned incomplete search results for {q}")
    return r["total_count"]


def main():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    if len(repos) != user["public_repos"]:
        raise ValueError("Repository list does not match the public repository count")

    base = f"https://github.com/users/{USER}/contributions"
    window, window_total = parse_calendar(get(base))
    today = dt.date.fromisoformat(max(window))
    history = {}
    for year in range(int(user["created_at"][:4]), today.year + 1):
        days, _ = parse_calendar(get(f"{base}?from={year}-01-01&to={year}-12-31"))
        history.update({d: c for d, (c, _) in days.items() if d <= today.isoformat()})
    history.update({d: c for d, (c, _) in window.items()})
    current, longest = streaks(history, today)

    languages = {}
    for r in repos:
        # Skip forks and this profile repo, so the README's own tooling is not counted.
        if not r["fork"] and r["name"].lower() != USER:
            langs = api(f"/repos/{USER}/{r['name']}/languages")
            if langs:
                languages[r["name"]] = langs

    data = {
        "user": USER,
        "as_of": today.isoformat(),
        "account_created": user["created_at"][:10],
        "stats": {
            "contributions_12m": window_total,
            "active_days_12m": sum(1 for c, _ in window.values() if c),
            "commits": search_total("commits", f"author:{USER}"),
            "pull_requests": search_total("issues", f"author:{USER} type:pr"),
            "issues": search_total("issues", f"author:{USER} type:issue"),
            "public_repos": user["public_repos"],
            "stars": sum(r["stargazers_count"] for r in repos if not r["fork"]),
        },
        "streak": {"current": current, "longest": longest},
        "calendar": [[d, *window[d]] for d in sorted(window)],
        "history": {d: c for d, c in sorted(history.items()) if c},
        "languages": languages,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print(json.dumps({"as_of": data["as_of"], **data["stats"], **data["streak"]}, indent=1))


if __name__ == "__main__":
    main()
