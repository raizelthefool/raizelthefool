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

def box(x, y, w, h, fill="#fff"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" stroke="#cbd8ee"/>'

def render(stats, days, image):
    blue = "#46659a"
    cur, best = streaks(days)
    total = sum(days.values())
    s = [box(1, 1, 488, 258), box(511, 1, 488, 258), box(1, 281, 998, 278, "url(#activityGradient)")]
    s.append(
        '<g clip-path="url(#activityClip)">'
        '<path d="M0 390 C145 350 235 430 385 392 S650 350 790 392 S925 425 1000 380 V560 H0Z" fill="#42c5e8" opacity=".11"/>'
        '<path d="M0 438 C155 398 270 470 430 432 S690 397 835 438 S940 460 1000 425 V560 H0Z" fill="#78e8f2" opacity=".09"/>'
        '<path d="M0 485 C170 450 280 515 450 480 S720 450 860 486 S950 510 1000 478 V560 H0Z" fill="#2a9ed4" opacity=".16"/>'
        '<g fill="#d9fbff" opacity=".22">'
        '<circle cx="126" cy="378" r="5"/><circle cx="286" cy="427" r="3"/>'
        '<circle cx="462" cy="386" r="4"/><circle cx="620" cy="455" r="5"/>'
        '<circle cx="812" cy="382" r="3"/><circle cx="923" cy="447" r="4"/>'
        '</g>'
        '<g fill="none" stroke="#d9fbff" stroke-width="1.5" opacity=".28">'
        '<circle cx="205" cy="468" r="8"/><circle cx="535" cy="405" r="7"/>'
        '<circle cx="740" cy="478" r="9"/><circle cx="884" cy="365" r="6"/>'
        '</g></g>'
    )
    s.append(f'<image x="240" y="12" width="236" height="236" href="data:image/jpeg;base64,{image}"/>')
    s.append(text(28, 40, f"{USER}&#8217;s GitHub Stats", 20, blue, bold=True))
    rows = [("Total contributions", total)] + stats
    for i, (label, value) in enumerate(rows):
        y = 85 + i * 32
        s += [text(28, y, label), text(225, y, f"{value:,}", anchor="end", bold=True)]
    s.append(text(535, 40, "Contribution Streak", 20, blue, bold=True))
    for x, value, label in [(595, total, "Contributions"), (755, cur, "Current streak"), (915, best, "Longest streak")]:
        s += [text(x, 145, f"{value:,}", 32, blue, "middle", True), text(x, 175, label, anchor="middle")]
    s.append('<circle cx="755" cy="145" r="65" fill="none" stroke="#8ba9d6" stroke-width="4"/>')

    last = [NOW.date() - dt.timedelta(days=i) for i in range(29, -1, -1)]
    vals = [days.get(d.isoformat(), 0) for d in last]
    top = max(max(vals), 4)
    pts = [(60 + i * 910 / 29, 505 - v / top * 160) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    s.append(text(28, 320, "Contribution Activity", 20, "#ffffff", bold=True))
    s.append(text(972, 320, f"{sum(vals):,} in the last 30 days", color="#c9d6ff", anchor="end"))
    s += [text(45, 510, "0", 12, "#c9d6ff", "end"), text(45, 350, top, 12, "#c9d6ff", "end")]
    s.append(f'<polygon points="60,505 {line} 970,505" fill="#6fd3ff" opacity=".18"/>')
    s.append(f'<polyline points="{line}" fill="none" stroke="#6fd3ff" stroke-width="2.5"/>')
    for i in (0, 7, 14, 21, 29):
        s.append(text(f"{pts[i][0]:.0f}", 532, last[i].strftime("%b %d"), 12, "#c9d6ff", "middle"))
    defs = (
        '<defs>'
        '<linearGradient id="activityGradient" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#101b49"/>'
        '<stop offset="58%" stop-color="#17487a"/>'
        '<stop offset="100%" stop-color="#146b86"/>'
        '</linearGradient>'
        '<clipPath id="activityClip"><rect x="1" y="281" width="998" height="278" rx="18"/></clipPath>'
        '</defs>'
    )
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" '
            'font-family="Segoe UI, Ubuntu, sans-serif">' + defs + "".join(s) + "</svg>")

if __name__ == "__main__":
    with open("img/furina.jpg", "rb") as f:
        image = base64.b64encode(f.read()).decode()
    os.makedirs("profile", exist_ok=True)
    with open("profile/activity.svg", "w") as f:
        f.write(render(*fetch(), image))