"""One compact, self-contained SVG stats card."""

from datetime import date
from math import cos, pi, sin
from xml.sax.saxutils import escape

BG, INK, SOFT = "#141C25", "#F5EFE1", "#B6C5CB"
LINE, MINT, GOLD = "#2A3742", "#93DFCA", "#F5BC78"
MONO = "ui-monospace,DejaVu Sans Mono,monospace"
SANS = "Arial,DejaVu Sans,sans-serif"
SERIF = "Georgia,DejaVu Serif,serif"
W, H = 500, 226
NAMES = {"commits_12m": "commits", "prs": "PRs", "issues": "issues", "reviews": "reviews",
         "stars": "stars", "followers": "followers"}


def label(x, y, value, size=14, color=INK, font=SANS, anchor="start", bold=False):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" '
            f'font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">'
            f'{escape(str(value))}</text>')


def arc(cx, cy, r, share):
    # Clockwise from 12 o'clock; a full circle cannot be drawn as one arc, so cap just below 1.
    share = min(max(share, 0), 0.9999)
    angle = 2 * pi * share - pi / 2
    x, y = cx + r * cos(angle), cy + r * sin(angle)
    return (f'<path d="M{cx} {cy - r} A{r} {r} 0 {int(share > .5)} 1 {x:.2f} {y:.2f}" '
            f'fill="none" stroke="{MINT}" stroke-width="7" stroke-linecap="round"/>')


def stats_card(history, goal):
    row = history[-1]
    rows = [("Stars earned", row["stars"]), ("Commits (last 12 months)", row["commits_12m"]),
            ("Pull requests", row["prs"]), ("Issues", row["issues"]), ("Code reviews", row["reviews"])]
    body = [f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
            label(24, 38, "Berkayr", 22, font=SERIF),
            label(24, 58, "Public GitHub stats, updated daily", 12, SOFT)]
    for i, (name, value) in enumerate(rows):
        y = 92 + i * 22
        body += [label(24, y, name, 13, SOFT), label(250, y, f"{value:,}", 13, INK, MONO, "end")]
    cx, cy, r = 400, 92, 40
    body += [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{LINE}" stroke-width="7"/>',
             arc(cx, cy, r, 1 - row["percentile"] / 100),
             label(cx, cy + 9, row["grade"], 26, MINT, SANS, "middle", True),
             label(cx, cy + r + 22, f'Top {row["percentile"]:.1f}%', 13, INK, MONO, "middle")]
    if len(history) > 1:
        gain = history[0]["percentile"] - row["percentile"]
        body.append(label(cx, cy + r + 38, f"{gain:+.1f} pts since {date.fromisoformat(history[0]['date']):%d %b}",
                          11, MINT if gain >= 0 else GOLD, MONO, "middle"))
    body.append(f'<path d="M24 {H - 36} H{W - 24}" stroke="{LINE}"/>')
    if goal:
        level, target, _, options = goal
        routes = " or ".join(f"+{n:,} {NAMES[k]}" for n, k in options[:2])
        text = f"Next: {level} at top {target:g}%" + (f"  ·  {routes}" if routes else "")
    else:
        text = "Grade S reached"
    body.append(label(24, H - 14, text, 12, GOLD))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="t"><title id="t">Berkayr GitHub stats: top '
            f'{row["percentile"]:.1f}%, grade {escape(row["grade"])}</title>\n' + "\n".join(body) + "\n</svg>\n")


def render(history, goal):
    return {"stats.svg": stats_card(history, goal)}
