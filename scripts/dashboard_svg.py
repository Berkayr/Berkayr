"""Self-contained SVG cards. All dimensions use a 600-unit design grid."""

from collections import Counter
from datetime import date, timedelta
from math import ceil
from xml.sax.saxutils import escape

from scripts.public_activity import DAY, year_start

BG, INK, SOFT = "#141C25", "#F5EFE1", "#B6C5CB"
LINE, DIM, MINT, GOLD = "#344550", "#638B8D", "#93DFCA", "#F5BC78"
MONO = "ui-monospace,DejaVu Sans Mono,monospace"
SANS = "Arial,DejaVu Sans,sans-serif"
SERIF = "Georgia,DejaVu Serif,serif"
LEFT, RIGHT = 24, 576


def number(n):
    return f"{n:,}" if n < 1_000_000 else f"{n / 1_000_000:.1f}M"


def label(x, y, value, size=17, color=INK, font=SANS, anchor="start", bold=False):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" '
            f'font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">'
            f'{escape(str(value))}</text>')


def rect(x, y, w, h, color, radius: float = 0, title=""):
    tooltip = f"<title>{escape(title)}</title>" if title else ""
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'rx="{radius}" fill="{color}">{tooltip}</rect>')


def rule(x, y, end, color=LINE):
    return f'<path d="M{x} {y} H{end}" stroke="{color}" fill="none"/>'


def card(height, title, description, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height * 1.4:g}" '
            f'viewBox="0 0 600 {height}" role="img" aria-labelledby="title desc">\n'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>\n'
            + rect(0, 0, 600, height, BG, 12) + "\n" + "\n".join(body) + "\n</svg>\n")


def monday(day):
    return day - timedelta(days=day.weekday())


def weekly_totals(commits):
    weeks = Counter()
    for day, count in commits.items():
        weeks[monday(day)] += count
    return weeks


def overview(today, commits, row):
    total = row["commits_12m"]
    body = [
        f'<g fill="{BG}" stroke="{MINT}" stroke-width="2.5"><path d="M31 59V26 M31 49 C31 39 48 46 48 33"/>'
        '<circle cx="31" cy="59" r="4"/><circle cx="31" cy="26" r="4"/><circle cx="48" cy="33" r="4"/></g>',
        label(66, 62, "Berkayr", 48, font=SERIF),
        label(LEFT, 94, "Linux tools and device protocol reverse engineering.", 18),
        label(LEFT, 121, "Committing publicly since 1 November 2026.", 17, SOFT),
        rect(429, 20, 147, 48, "#203A3A", 8),
        label(442, 52, row["grade"], 26, MINT, bold=True),
        label(563, 49, f'Top {row["percentile"]:.1f}%', 14, MINT, MONO, "end"),
        rule(LEFT, 149, RIGHT), label(LEFT, 185, "Weekly commits", 26, font=SERIF),
        label(RIGHT, 184, f"{number(total)} in 12 months", 16, SOFT, anchor="end"),
    ]
    weekly = weekly_totals(commits)
    last = monday(today)
    first = max(last - 51 * 7 * DAY, min(weekly, default=last))
    count = (last - first).days // 7 + 1
    peak = max((value for week, value in weekly.items() if week >= first), default=0)
    top = max(2, 2 * ceil(peak / 2))
    left = 60
    slot = (RIGHT - left) / count
    for tick in (0, top // 2, top):
        y = 313 - tick * 91 / top
        body.extend([rule(left, y, RIGHT), label(left - 8, y + 4, number(tick), 13, SOFT, MONO, "end")])
    for i in range(count):
        week = first + i * 7 * DAY
        value = weekly[week]
        height = value * 91 / top
        width = min(slot * .69, 58)
        body.append(rect(left + (i + .5) * slot - width / 2, 313 - height, width, height,
                         GOLD if week == last else MINT, min(3, width / 3), f"Week of {week}: {value} commits"))
        if count <= 9:
            body.append(label(left + (i + .5) * slot, 307 - height, number(value), 14, SOFT, MONO, "middle"))
    body += [label(left, 337, first.strftime("Week of %d %b"), 14, SOFT, MONO),
             label(RIGHT, 337, last.strftime("Current week of %d %b"), 14, GOLD, MONO, "end")]
    recent = sum(n for day, n in commits.items() if 0 <= (today - day).days < 28)
    previous = sum(n for day, n in commits.items() if 28 <= (today - day).days < 56)
    change = f"{(recent - previous) / previous:+.0%}" if previous else f"+{number(recent)} commits"
    body += [label(LEFT, 378, change, 24, MINT, bold=True),
             label(RIGHT, 377, "Past 28 days vs. previous 28 days", 16, SOFT, anchor="end")]
    return card(402, "Berkayr’s public GitHub activity",
                f'{total} commits in the past year. {change} across the last two 28-day periods.', body)


def rank_card(today, history, goal):
    row = history[-1]
    points = [r for r in history if r["date"] >= year_start(today).isoformat()]
    values = [r["percentile"] for r in points]
    best, worst = min(values), max(values)
    mid = (best + worst) / 2
    span = max(2, worst - best)
    top, bottom = max(0, mid - span * .6), min(100, mid + span * .6)
    start = date.fromisoformat(points[0]["date"])
    body = [label(LEFT, 42, "Rank journey", 29, font=SERIF),
            label(RIGHT, 40, "Lower percentile ranks higher", 16, SOFT, anchor="end")]
    for y, value in ((76, top), (154, bottom)):
        body.extend([rule(LEFT, y, 493), label(RIGHT, y + 5, f"{value:.1f}%", 14, SOFT, MONO, "end")])
    coords = []
    for row_i in points:
        day = date.fromisoformat(row_i["date"])
        x = LEFT + 469 * (day - start).days / max(1, (today - start).days)
        y = 76 + 78 * (row_i["percentile"] - top) / (bottom - top)
        coords.append((x, y))
    if len(coords) > 1:
        path = " ".join(f"{x:.2f},{y:.2f}" for x, y in coords)
        body += [f'<polygon points="{LEFT},154 {path} 493,154" fill="#213B3C"/>',
                 f'<polyline points="{path}" fill="none" stroke="{MINT}" stroke-width="3"/>']
    else:
        body.append(label(52, 118, "First observation", 15, SOFT))
    x, y = coords[-1]
    body += [f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="{MINT}"/>',
             label(LEFT, 180, start.strftime("%d %b %Y"), 14, SOFT, MONO),
             label(259, 180, "github-readme-stats estimate", 14, SOFT, anchor="middle")]
    if start < today:
        body.append(label(493, 180, today.strftime("%d %b %Y"), 14, SOFT, MONO, "end"))
    body.append(rule(LEFT, 201, RIGHT))
    names = {"commits_12m": "commits", "prs": "PRs", "issues": "issues", "reviews": "reviews",
             "stars": "stars", "followers": "followers"}
    if goal:
        level, target, progress, options = goal
        body += [label(LEFT, 241, f'Next grade   {row["grade"]} → {level}', 25, font=SERIF),
                 label(RIGHT, 240, f"Target: top {target:g}%", 17, GOLD, anchor="end"),
                 rect(LEFT, 260, 552, 7, LINE, 3), rect(LEFT, 260, 552 * progress, 7, GOLD, 3)]
        routes = [f"+{n:,} {names[key]}" for n, key in options[:3]]
        body.append(label(LEFT, 301, "  or  ".join(routes) if routes else "Combine gains across metrics.", 20, GOLD))
    else:
        body.append(label(LEFT, 254, "Grade S reached", 30, GOLD, SERIF))
    body += [rule(LEFT, 322, RIGHT)]
    for i, key in enumerate(("prs", "issues", "reviews", "stars", "followers")):
        x = LEFT + i * 112
        body += [label(x, 355, number(row[key]), 23), label(x, 379, names[key], 16, SOFT)]
    return card(400, "Public rank history and next grade", "Daily estimates using the github-readme-stats model.", body)


def calendar(body, today, daily):
    start = year_start(today)
    first = monday(start)
    weeks = (monday(today) - first).days // 7 + 1
    slot = 524 / weeks
    peak = max(daily.values(), default=0)
    palette = [LINE, "#365C5E", "#548883", "#72ADA2", MINT]
    for i in range((today - start).days + 1):
        day = start + i * DAY
        week = (monday(day) - first).days // 7
        n = daily[day]
        index = 0 if not n else 1 + min(3, int(4 * (n / peak) ** .5))
        body.append(rect(52 + week * slot, 130 + day.weekday() * 10, slot - 1.6, 8.4,
                         palette[index], 1.5, f"{day}: {n} contributions"))
    body += [label(LEFT, 139, "M", 13, SOFT, MONO), label(LEFT, 198, "S", 13, SOFT, MONO),
             label(52, 220, start.strftime("%d %b %Y"), 14, SOFT, MONO),
             label(RIGHT, 220, today.strftime("%d %b %Y"), 14, SOFT, MONO, "end")]


def rhythm(today, daily, commits, hours, streak):
    current, longest = streak
    best = max(sorted(daily), key=daily.__getitem__, default=None)
    weeks = weekly_totals(commits)
    best_week = max(sorted(weeks), key=weeks.__getitem__, default=None)
    body = [label(LEFT, 43, "Public contributions", 29, font=SERIF),
            label(RIGHT, 41, "Rolling year", 16, SOFT, anchor="end"),
            label(LEFT, 86, f"{current}-day streak", 27, MINT, bold=True),
            label(RIGHT, 86, f"Longest: {longest} days", 19, SOFT, anchor="end")]
    calendar(body, today, daily)
    best_day_text = f"{number(daily[best])} on {best:%d %b}" if best else "No activity yet"
    best_week_text = f"{number(weeks[best_week])} from {best_week:%d %b}" if best_week else "No commits yet"
    body += [label(LEFT, 260, "Best contribution day", 16, SOFT),
             label(LEFT, 289, best_day_text, 23), label(309, 260, "Best commit week", 16, SOFT),
             label(309, 289, best_week_text, 23), rule(LEFT, 315, RIGHT),
             label(LEFT, 357, "When I code", 29, font=SERIF)]
    periods = {"Night owl": (*range(22, 24), *range(6)), "Early bird": range(6, 14), "Daytime": range(14, 22)}
    winner = max(periods, key=lambda group: sum(hours[h] for h in periods[group]))
    body.append(label(RIGHT, 355, winner if sum(hours) else "No timestamps yet", 18, GOLD, anchor="end"))
    peak = max(hours)
    for hour, n in enumerate(hours):
        height = 68 * n / max(1, peak)
        body.append(rect(LEFT + hour * 23, 454 - height, 17, height,
                         GOLD if hour in periods[winner] else DIM, 2, f"{hour:02d}:00 — {n} commits"))
    body.append(rule(LEFT, 454, RIGHT))
    for hour in (0, 6, 12, 18, 23):
        body.append(label(LEFT + 23 * hour + 8, 477, f"{hour:02d}", 14, SOFT, MONO, "middle"))
    body += [label(LEFT, 511, "Warsaw local time", 16, SOFT),
             label(RIGHT, 511, f"{number(sum(hours))} timestamped commits", 16, SOFT, anchor="end")]
    return card(535, "Contribution streaks, records and commit hours",
                f"{current}-day current streak. {longest}-day record. Commit hours in Europe/Warsaw.", body)


def render(today, daily, commits, hours, history, goal, streak):
    return {"activity.svg": overview(today, commits, history[-1]),
            "rank.svg": rank_card(today, history, goal),
            "rhythm.svg": rhythm(today, daily, commits, hours, streak)}
