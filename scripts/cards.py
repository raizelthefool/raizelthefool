import base64, datetime as dt, json, os, urllib.request

USER = os.environ.get("USERNAME", "raizelthefool")
NOW = dt.datetime.now(dt.timezone.utc)

def gql(query, **v):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": v}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    res = json.load(urllib.request.urlopen(req, timeout=60))
    if "errors" in res:
        raise SystemExit(res["errors"])
    return res["data"]["user"]

def fetch():
    u = gql("""query($u:String!){user(login:$u){
      pullRequests{totalCount} issues{totalCount}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){
        totalCount nodes{stargazerCount}}
      contributionsCollection{contributionYears}}}""", u=USER)
    days = {}
    for y in u["contributionsCollection"]["contributionYears"]:
        end = min(NOW, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        c = gql("""query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
          contributionsCollection(from:$f,to:$t){contributionCalendar{
          weeks{contributionDays{date contributionCount}}}}}}""",
          u=USER, f=f"{y}-01-01T00:00:00Z", t=end.strftime("%Y-%m-%dT%H:%M:%SZ"))
        for w in c["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    r = u["repositories"]
    stats = [("Stars earned", sum(n["stargazerCount"] for n in r["nodes"])),
             ("Pull requests", u["pullRequests"]["totalCount"]),
             ("Issues opened", u["issues"]["totalCount"]),
             ("Public repositories", r["totalCount"])]
    return stats, days

def streaks(days):
    today = NOW.date().isoformat()
    best = run = 0
    for date in sorted(d for d in days if d <= today):
        if days[date]:
            run += 1
            best = max(best, run)
        elif date != today:  # hari ini belum selesai
            run = 0
    return run, best

def text(x, y, s, size=14, color="#4a5568", anchor="start", bold=False):
    w = ' font-weight="600"' if bold else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{w}>{s}</text>'

def box(x, y, w, h, fill="#fff", stroke="#d4e2ef"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" stroke="{stroke}"/>'


def icon(name, x, y):
    shapes = {
        "star": '<path d="m9 1.5 2.3 4.7 5.2.8-3.8 3.7.9 5.2L9 13.4 4.4 16l.9-5.2-3.8-3.7 5.2-.8z"/>',
        "activity": '<path d="M1.5 9h3l2-5 3.5 10 2-5h3.5"/>',
        "pull": '<circle cx="5" cy="3.5" r="1.5"/><circle cx="5" cy="14.5" r="1.5"/><circle cx="13" cy="5.5" r="1.5"/><path d="M5 5v8M13 7c0 5-3 6-6 6"/>',
        "issue": '<circle cx="9" cy="9" r="7"/><path d="M9 5.5v4M9 12.5h.01"/>',
        "repo": '<path d="M3 2.5h12v13H3zM6 2.5v13M8.5 5.5h4M8.5 8.5h4"/>',
    }
    return (
        f'<g transform="translate({x} {y})" fill="none" stroke="#d8f4ff" '
        f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{shapes[name]}</g>'
    )


def bubbles(x, y, scale=1):
    return (
        f'<g transform="translate({x} {y}) scale({scale})" fill="none" '
        'stroke="#d1f3ff" stroke-width="1.2" opacity=".9">'
        '<circle cx="0" cy="0" r="6"/><circle cx="10" cy="-8" r="3"/>'
        '<circle cx="-9" cy="-8" r="2.5"/>'
        '<path d="M-2 -3A4 4 0 0 1 2 -5M9 -9A2 2 0 0 1 11 -10"/>'
        '</g>'
    )


def render(stats, days, image, summary=None):
    blue = "#f3fbff"
    cur, best = streaks(days)
    total = sum(days.values())
    if summary is not None:
        total = summary["total"]
        cur = summary["current"]
        best = summary["best"]

    defs = (
        '<defs>'
        '<linearGradient id="cardGradient" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#1a65a7"/>'
        '<stop offset="100%" stop-color="#329bc2"/>'
        '</linearGradient>'
        '<linearGradient id="activityGradient" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#155ca4"/>'
        '<stop offset="55%" stop-color="#187db8"/>'
        '<stop offset="100%" stop-color="#2998c4"/>'
        '</linearGradient>'
        '<clipPath id="leftCardClip"><rect x="1" y="1" width="488" height="258" rx="18"/></clipPath>'
        '<clipPath id="rightCardClip"><rect x="511" y="1" width="488" height="258" rx="18"/></clipPath>'
        '<clipPath id="activityClip"><rect x="1" y="281" width="998" height="278" rx="18"/></clipPath>'
        '</defs>'
    )
    s = [box(1, 1, 488, 258, "url(#cardGradient)", "#7cc9ea"),
         box(511, 1, 488, 258, "url(#cardGradient)", "#7cc9ea"),
         box(1, 281, 998, 278, "url(#activityGradient)", "#7cc9ea")]
    s.append(
        '<g clip-path="url(#leftCardClip)">'
        '<path d="M320 1H490V139C444 118 409 89 382 59S339 19 320 1Z" fill="#58c2dc" opacity=".2"/>'
        '<path d="M327 18C365 63 402 99 490 113" fill="none" stroke="#c4f3ff" stroke-width="2" opacity=".32"/>'
        '<g fill="none" stroke="#d2f5ff" stroke-width="1.5" opacity=".48">'
        '<circle cx="448" cy="163" r="7"/><circle cx="475" cy="185" r="4"/>'
        '<circle cx="423" cy="210" r="3"/>'
        '</g>'
        '</g>'
        '<g clip-path="url(#rightCardClip)">'
        '<path d="M825 1H1000V145C945 122 902 86 871 49S840 12 825 1Z" fill="#58c2dc" opacity=".2"/>'
        '<path d="M840 15C879 63 928 106 1000 122" fill="none" stroke="#c4f3ff" stroke-width="2" opacity=".32"/>'
        '<g fill="none" stroke="#d2f5ff" stroke-width="1.5" opacity=".48">'
        '<circle cx="954" cy="166" r="7"/><circle cx="980" cy="190" r="4"/>'
        '</g>'
        '</g>'
        '<g clip-path="url(#activityClip)">'
        '<path d="M750 281H1000V405C928 380 862 333 812 281Z" fill="#49b2d6" opacity=".2"/>'
        '<path d="M0 430C145 390 244 458 390 428S668 394 806 430S922 458 1000 421V560H0Z" fill="#44b4d8" opacity=".2"/>'
        '<path d="M0 477C152 439 270 502 433 472S703 439 848 478S941 500 1000 466V560H0Z" fill="#79d4e7" opacity=".19"/>'
        '<path d="M0 520C179 488 306 535 477 513S749 492 1000 521V560H0Z" fill="#0d68a9" opacity=".18"/>'
        '<path d="M0 430C145 390 244 458 390 428S668 394 806 430S922 458 1000 421" fill="none" stroke="#b8eff8" stroke-width="2" opacity=".25"/>'
        '<g fill="none" stroke="#d2f5ff" stroke-width="1.5" opacity=".46">'
        '<circle cx="918" cy="369" r="8"/><circle cx="950" cy="397" r="5"/>'
        '<circle cx="880" cy="425" r="4"/><circle cx="934" cy="449" r="10"/>'
        '<circle cx="846" cy="390" r="3"/>'
        '</g>'
        '<g fill="#d2f5ff" opacity=".34">'
        '<circle cx="918" cy="369" r="2"/><circle cx="950" cy="397" r="1.5"/>'
        '<circle cx="934" cy="449" r="2.5"/>'
        '</g>'
        '</g>'
    )

    rows = stats[:1] + [("Total contributions", total)] + stats[1:]
    icons = ("star", "activity", "pull", "issue", "repo")
    s.append(text(28, 38, f"{USER}&#8217;s GitHub Stats", 20, blue, bold=True))
    s.append(text(28, 61, f"@{USER}", 12, "#d6f2ff"))
    for i, ((label, value), icon_name) in enumerate(zip(rows, icons)):
        y = 91 + i * 27
        s += [icon(icon_name, 30, y - 12), text(56, y, label, 13, "#e1f4ff"),
              text(272, y, f"{value:,}", 14, "#ffffff", anchor="end", bold=True)]
    s.append(f'<image x="282" y="44" width="200" height="200" href="data:image/png;base64,{image}"/>')

    s.append(text(535, 38, "Contribution Streak", 20, blue, bold=True))
    s.append(text(535, 61, "All-time GitHub activity", 12, "#d6f2ff"))
    s.append('<line x1="678" y1="91" x2="678" y2="190" stroke="#c5effa" opacity=".45"/>')
    s.append('<line x1="832" y1="91" x2="832" y2="190" stroke="#c5effa" opacity=".45"/>')
    s.append('<circle cx="755" cy="139" r="54" fill="none" stroke="#c5effa" stroke-width="3.5"/>')
    s.append(bubbles(755, 84, .9))
    s.append(bubbles(872, 75, .55))
    for x, value, label in [(600, total, "Contributions"),
                            (755, cur, "Current streak"),
                            (910, best, "Longest streak")]:
        s.append(text(x, 144, f"{value:,}", 30, blue, "middle", True))
        s.append(text(x, 171, label, 12, "#e1f4ff", "middle"))
    s.append(text(600, 196, "All time", 10, "#c7eafa", "middle"))
    s.append(text(755, 215, "One day at a time", 10, "#c7eafa", "middle"))
    s.append(text(910, 196, "Best run", 10, "#c7eafa", "middle"))

    last = [NOW.date() - dt.timedelta(days=i) for i in range(29, -1, -1)]
    vals = [days.get(d.isoformat(), 0) for d in last]
    top = max(max(vals), 4)
    pts = [(60 + i * 910 / 29, 500 - v / top * 120) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    s.append(text(28, 320, "Contribution Activity", 20, "#f3fbff", bold=True))
    s.append(text(930, 320, f"{last[0].strftime('%b %d')} - {last[-1].strftime('%b %d, %Y')}",
                  12, "#d6f2ff", anchor="end"))
    s.append(bubbles(963, 311, .65))
    for fraction in (0, .5, 1):
        y = 500 - fraction * 120
        s.append(f'<line x1="60" y1="{y:.1f}" x2="970" y2="{y:.1f}" '
                 'stroke="#c5effa" stroke-dasharray="3 6" opacity=".32"/>')
        s.append(text(48, y + 4, f"{round(top * fraction):,}", 11, "#d6f2ff", "end"))
    s.append(f'<polygon points="60,500 {line} 970,500" fill="#a8eff8" opacity=".19"/>')
    s.append(f'<polyline points="{line}" fill="none" stroke="#d5f8ff" stroke-width="2.5"/>')
    for i, (x, y) in enumerate(pts):
        color = "#f0b5d2" if i == len(pts) - 1 else "#d5f8ff"
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{color}"/>')
    for i in (0, 4, 9, 14, 19, 24, 29):
        s.append(text(f"{pts[i][0]:.0f}", 523, last[i].strftime("%b %d"), 11, "#d6f2ff", "middle"))
    s.append(text(28, 548, f"{sum(vals):,} contributions in the last 30 days", 11, "#d6f2ff"))
    s.append(text(972, 548, f"Updated {NOW.strftime('%Y-%m-%d')} UTC", 11, "#d6f2ff", "end"))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" '
            'font-family="Segoe UI, Ubuntu, sans-serif">' + defs + "".join(s) + "</svg>")

if __name__ == "__main__":
    with open("img/furina.png", "rb") as f:
        image = base64.b64encode(f.read()).decode()
    os.makedirs("profile", exist_ok=True)
    with open("profile/activity.svg", "w") as f:
        f.write(render(*fetch(), image))