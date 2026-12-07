"""Compact stats card in the style of github-readme-stats, light and dark variants."""

from datetime import date
from xml.sax.saxutils import escape

# Octicons (MIT, GitHub) as used by github-readme-stats (MIT).
ICONS = {
    "star": "<path fill-rule=\"evenodd\" d=\"M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75.75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z\"/>",
    "commits": "<path fill-rule=\"evenodd\" d=\"M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z\"/>",
    "prs": "<path fill-rule=\"evenodd\" d=\"M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z\"/>",
    "issues": "<path fill-rule=\"evenodd\" d=\"M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm9 3a1 1 0 11-2 0 1 1 0 012 0zm-.25-6.25a.75.75 0 00-1.5 0v3.5a.75.75 0 001.5 0v-3.5z\"/>",
    "reviews": "<path fill-rule=\"evenodd\" d=\"M8 2c1.981 0 3.671.992 4.933 2.078 1.27 1.091 2.187 2.345 2.637 3.023a1.62 1.62 0 0 1 0 1.798c-.45.678-1.367 1.932-2.637 3.023C11.67 13.008 9.981 14 8 14c-1.981 0-3.671-.992-4.933-2.078C1.797 10.83.88 9.576.43 8.898a1.62 1.62 0 0 1 0-1.798c.45-.677 1.367-1.931 2.637-3.022C4.33 2.992 6.019 2 8 2ZM1.679 7.932a.12.12 0 0 0 0 .136c.411.622 1.241 1.75 2.366 2.717C5.176 11.758 6.527 12.5 8 12.5c1.473 0 2.825-.742 3.955-1.715 1.124-.967 1.954-2.096 2.366-2.717a.12.12 0 0 0 0-.136c-.412-.621-1.242-1.75-2.366-2.717C10.824 4.242 9.473 3.5 8 3.5c-1.473 0-2.825.742-3.955 1.715-1.124.967-1.954 2.096-2.366 2.717ZM8 10a2 2 0 1 1-.001-3.999A2 2 0 0 1 8 10Z\"/>"
}
THEMES = {
    "stats.svg": {"bg": "#FFFEFE", "border": "#E4E2E2", "text": "#434D58", "icon": "#4C71F2",
                  "accent": "#2F80ED", "track": "#2F80ED33", "goal": "#9A6700"},
    "stats-dark.svg": {"bg": "#0D1117", "border": "#30363D", "text": "#C3D1D9", "icon": "#1F6FEB",
                       "accent": "#58A6FF", "track": "#58A6FF33", "goal": "#D29922"},
}
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Sans-Serif"
NAMES = {"commits_12m": "commits", "prs": "PRs", "issues": "issues", "reviews": "reviews",
         "stars": "stars", "followers": "followers"}
W, H, R = 467, 180, 40


def text(x, y, value, size, color, anchor="start", weight=600):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def card(history, goal, c):
    row = history[-1]
    rows = [("star", "Total Stars Earned", row["stars"]), ("commits", "Total Commits (last year)", row["commits_12m"]),
            ("prs", "Total PRs", row["prs"]), ("issues", "Total Issues", row["issues"]),
            ("reviews", "Code Reviews", row["reviews"])]
    body = [f'<rect x="0.5" y="0.5" rx="4.5" width="{W - 1}" height="{H - 1}" fill="{c["bg"]}" stroke="{c["border"]}"/>']
    for i, (icon, name, value) in enumerate(rows):
        y = 30 + i * 25
        body += [f'<svg x="25" y="{y - 12.5}" width="16" height="16" viewBox="0 0 16 16" fill="{c["icon"]}">{ICONS[icon]}</svg>',
                 text(50, y, f"{name}:", 14, c["text"]), text(250, y, f"{value:,}", 14, c["text"], weight=700)]
    cx, cy = 385, 77
    share = max(0.0, min(1.0, 1 - row["percentile"] / 100))
    length = 2 * 3.14159265 * R
    body += [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{c["track"]}" stroke-width="6"/>',
             f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{c["accent"]}" stroke-width="6" '
             f'stroke-linecap="round" stroke-dasharray="{length * share:.2f} {length:.2f}" '
             f'transform="rotate(-90 {cx} {cy})"/>',
             text(cx, cy - 4, "Top", 14, c["text"], "middle", 600),
             text(cx, cy + 15, f'{row["percentile"]:.1f}%', 16, c["text"], "middle", 700)]
    if len(history) > 1:
        gain = history[0]["percentile"] - row["percentile"]
        since = date.fromisoformat(history[0]["date"])
        body.append(text(cx, cy + R + 22, f"{gain:+.1f} since {since:%d %b}", 12,
                         c["accent"] if gain >= 0 else c["goal"], "middle", 600))
    if goal:
        _, target, _, options = goal
        routes = " or ".join(f"+{n:,} {NAMES[k]}" for n, k in options[:2])
        body.append(text(25, H - 18, f"Next: top {target:g}%" + (f"  ·  {routes}" if routes else ""),
                         12, c["goal"], weight=600))
    title = f'GitHub stats: top {row["percentile"]:.1f}%'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="t"><title id="t">{escape(title)}</title>\n'
            + "\n".join(body) + "\n</svg>\n")


def render(history, goal):
    return {name: card(history, goal, colors) for name, colors in THEMES.items()}
