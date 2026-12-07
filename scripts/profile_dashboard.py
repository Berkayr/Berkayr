"""Generate the GitHub profile cards from public repositories or an offline fixture."""

import argparse
import json
import os
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.dashboard_svg import render
from scripts.public_activity import DAY, WARSAW, api, collect, instant, public, year_start


# Percentile model from github-readme-stats, calculateRank (MIT, Anurag Hazra).
METRICS = {"stars": (4, 50), "prs": (3, 50), "reviews": (1, 2),
           "commits_12m": (2, 250), "followers": (1, 10), "issues": (1, 25)}
GRADES = [(1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"),
          (62.5, "B"), (75, "B-"), (87.5, "C+"), (100, "C")]


def residual(key, value):
    weight, median = METRICS[key]
    ratio = value / median
    return weight * (1 / (1 + ratio) if key in ("stars", "followers") else 2 ** -ratio)


def rank(totals):
    percentile = sum(residual(key, totals[key]) for key in METRICS) / 12 * 100
    return percentile, next(grade for limit, grade in GRADES if percentile <= limit)


def next_goal(totals):
    percentile, grade = rank(totals)
    index = next(i for i, (_, level) in enumerate(GRADES) if level == grade)
    if index == 0:
        return None
    target, level = GRADES[index - 1]
    options = []
    for key in METRICS:
        floor = sum(residual(k, totals[k]) for k in METRICS if k != key) / 12 * 100
        if floor >= target:
            continue
        def reaches(delta):
            return rank({**totals, key: totals[key] + delta})[0] <= target
        low, high = 0, 1
        while not reaches(high):
            low, high = high, high * 2
        while high - low > 1:
            middle = (low + high) // 2
            if reaches(middle):
                high = middle
            else:
                low = middle
        options.append((high, key))
    progress = (GRADES[index][0] - percentile) / (GRADES[index][0] - target)
    return level, target, progress, sorted(options)


def summarize(data):
    today = date.fromisoformat(data["date"])
    start = year_start(today)
    totals = dict.fromkeys(METRICS, 0)
    totals["followers"] = data["followers"]
    daily, commits = Counter(), Counter()
    hours = [0] * 24
    for repo in data["repositories"]:
        if not public(repo):
            continue
        if repo.get("owned") and repo["fork"] is False:
            totals["stars"] += repo["stars"]
        for day, kind, count in repo["events"]:
            day = date.fromisoformat(day)
            if day > today:
                continue
            if kind in ("reviews", "prs", "issues"):
                totals[kind] += count
            if day >= start:
                daily[day] += count
                if kind == "commits":
                    commits[day] += count
        for stamp in repo["timestamps"]:
            dt = instant(stamp)
            if start <= dt.astimezone(timezone.utc).date() <= today:
                hours[dt.astimezone(WARSAW).hour] += 1
    totals["commits_12m"] = sum(commits.values())
    return today, totals, daily, commits, hours


def streaks(daily, today):
    days = sorted(day for day, count in daily.items() if count and day <= today)
    current = longest = 0
    previous = None
    for day in days:
        current = current + 1 if previous == day - DAY else 1
        longest = max(longest, current)
        previous = day
    return (current if previous in (today, today - DAY) else 0), longest


def update_history(history, today, totals):
    if not isinstance(history, list):
        raise ValueError("History must be a list of daily observations")
    percentile, grade = rank(totals)
    row = {"date": today.isoformat(), "percentile": percentile, "grade": grade, **totals}
    by_date = {}
    for old in history:
        # Refuse damaged or out-of-order future state before publishing a replacement.
        if date.fromisoformat(old["date"]) > today:
            raise ValueError("History contains a future observation")
        for key in METRICS:
            if type(old[key]) is not int or old[key] < 0:
                raise ValueError("Invalid history metric")
        if not 0 <= old["percentile"] <= 100 or old["grade"] not in dict(GRADES).values():
            raise ValueError("Invalid historical rank")
        by_date[old["date"]] = {key: old[key] for key in row}
    by_date[row["date"]] = row
    return [by_date[key] for key in sorted(by_date)]


def generate(data, out):
    today, totals, daily, commits, hours = summarize(data)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "history.json"
    previous = json.loads(path.read_text()) if path.exists() else data.get("history", [])
    history = update_history(previous, today, totals)
    images = render(today, daily, commits, hours, history, next_goal(totals), streaks(daily, today))
    for name, svg in images.items():
        (out / name).write_text(svg, encoding="utf-8")
    temporary = path.with_suffix(".tmp")
    temporary.write_text("[\n" + ",\n".join(json.dumps(row) for row in history) + "\n]\n")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "Berkayr"))
    args = parser.parse_args()
    if args.fixture:
        data = json.loads(args.fixture.read_text())
    else:
        data = collect(api(os.environ["GITHUB_TOKEN"]), args.user, datetime.now(timezone.utc))
    generate(data, args.out)


if __name__ == "__main__":
    main()
