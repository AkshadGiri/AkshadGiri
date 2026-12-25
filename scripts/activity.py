"""Draws assets/activity.svg: the last 26 weeks of contributions as a mountain ridge.

Run by .github/workflows/activity.yml. Needs GITHUB_TOKEN. Uses only the standard library.
"""
import json, os, urllib.request
from datetime import date

USER = "AkshadGiri"
WEEKS = 26
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "activity.svg")


def fetch():
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["firstDay"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in calendar["weeks"]]
    return weeks, calendar["totalContributions"]


def draw(weeks, total):
    weeks = weeks[-WEEKS:]
    width, left, right, base, height = 1000, 34, 966, 232, 128
    top = max(max(n for _, n in weeks), 1)
    step = (right - left) / (len(weeks) - 1)
    # Square root keeps quiet weeks visible beside a very busy one
    points = [(left + i * step, base - (n / top) ** 0.5 * height, n, day) for i, (day, n) in enumerate(weeks)]
    ridge = " ".join(f"L{x:.1f} {y:.1f}" for x, y, _, _ in points)
    ridge = "M" + ridge[1:]
    back = " ".join(f"L{x + 17:.1f} {base - (base - y) * 0.62 - 14:.1f}" for x, y, _, _ in points)
    active = sum(1 for _, n in weeks if n)
    best = max(points, key=lambda p: p[2])
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5 if n else 2.5}" fill="{"#ffcf73" if n else "#50638a"}"/>' for x, y, n, _ in points)
    months, seen = "", None
    for x, _, _, day in points[:-1]:
        month = date.fromisoformat(day).strftime("%b")
        if month != seen and (seen is not None or date.fromisoformat(day).day < 15):
            months += f'<text x="{x:.1f}" y="262" class="m">{month}</text>'
        seen = month
    anchor = "start" if best[0] < 200 else "end" if best[0] > 800 else "middle"
    label = (f"{total} contributions in the last year. Active in {active} of the last {len(weeks)} weeks. "
             f"Busiest week: {best[2]} contributions.")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 280" role="img" aria-label="{label}">
<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#e8eefb}}.m{{font-size:14px;fill:#9fb0cf}}
.r{{stroke-dasharray:1;stroke-dashoffset:0;animation:d 2.6s ease-out}}@keyframes d{{from{{stroke-dashoffset:1}}}}
@media(prefers-reduced-motion:reduce){{.r{{animation:none}}.p{{display:none}}}}</style>
<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1430"/><stop offset=".62" stop-color="#16465c"/><stop offset="1" stop-color="#0d2233"/></linearGradient>
<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5a7fa8"/><stop offset="1" stop-color="#14233d"/></linearGradient></defs>
<rect width="{width}" height="280" rx="10" fill="url(#s)"/>
<path d="M0 {base} {back} L{width} {base}Z" fill="#1d4257"/>
<path d="{ridge} L{right} {base} L{left} {base}Z" fill="url(#f)"/><rect y="{base}" width="{width}" height="10" fill="#0a1426"/>
<path id="t" d="{ridge}" pathLength="1" class="r" fill="none" stroke="#ffcf73" stroke-width="3" stroke-linejoin="round"/>{dots}
<circle class="p" r="8" fill="#ffe9b8" opacity=".75"><animateMotion dur="14s" repeatCount="indefinite" path="{ridge}"/></circle>
<text x="34" y="42" font-size="21" font-weight="700">{total} contributions in the last year</text>
<text x="966" y="42" font-size="16" text-anchor="end">active in {active} of the last {len(weeks)} weeks</text>
<text x="{best[0]:.1f}" y="{best[1] - 14:.1f}" font-size="14" text-anchor="{anchor}">{best[2]} in one week</text>{months}
</svg>'''


if __name__ == "__main__":
    svg = draw(*fetch())
    with open(OUT, "w", encoding="utf-8") as file:
        file.write(svg)
