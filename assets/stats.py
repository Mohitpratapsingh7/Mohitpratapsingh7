"""Draws stats-dark.svg and stats-light.svg. With GITHUB_TOKEN set it uses live data."""
import os, json, datetime as dt, urllib.request
from xml.sax.saxutils import escape
USER = "Mohitpratapsingh7"

# snapshot used until the first workflow run
data = {"total": 163, "current": 2, "longest": 27, "stats": [], "langs": [],
        "days": [(d, {23: 3, 24: 5, 27: 3, 29: 3, 30: 1}.get(d, 0)) for d in range(1, 32)]}

def gql(query, **v):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": v}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in res: raise SystemExit(res["errors"])
    return res["data"]["user"]

def live():
    u = gql("""query($u:String!){user(login:$u){createdAt
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
        nodes{stargazerCount languages(first:10){edges{size node{name}}}}}
      pullRequests{totalCount} issues{totalCount}}}""", u=USER)
    now = dt.datetime.now(dt.timezone.utc); days = {}
    for y in range(int(u["createdAt"][:4]), now.year + 1):
        c = gql("""query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
          contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
          u=USER, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z")
        for w in c["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if d["date"] <= now.date().isoformat(): days[d["date"]] = d["contributionCount"]
    seq = [days[k] for k in sorted(days)]
    longest = run = 0
    for n in seq:
        run = run + 1 if n else 0; longest = max(longest, run)
    cur = 0
    for n in reversed(seq if seq[-1] else seq[:-1]):   # an empty today doesn't end a streak
        if not n: break
        cur += 1
    repos = u["repositories"]; sizes = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    tot = sum(sizes.values()) or 1
    return {"total": sum(seq), "current": cur, "longest": longest,
        "stats": [("Public repositories", repos["totalCount"]), ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
                  ("Pull requests", u["pullRequests"]["totalCount"]), ("Issues", u["issues"]["totalCount"])],
        "langs": [(k, v * 100 / tot) for k, v in sorted(sizes.items(), key=lambda x: -x[1])[:5]],
        "days": [(int(k[-2:]), days[k]) for k in sorted(days)[-31:]]}

def draw(name, bg, panel, ink, mut, a, b, c, op, d):
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="660" viewBox="0 0 1180 660" role="img" aria-label="GitHub activity: {d["total"]} contributions, current streak {d["current"]}, longest {d["longest"]}." font-family="ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace">',
         f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1180" y2="0"><stop offset="0" stop-color="{a}"/><stop offset=".5" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient><pattern id="p" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="{mut}" stroke-opacity=".08"/></pattern></defs>',
         f'<rect x="1" y="1" width="1178" height="658" rx="22" fill="{bg}" stroke="url(#g)" stroke-width="1.5"/><rect x="2" y="2" width="1176" height="656" rx="21" fill="url(#p)"/>']
    def box(x, y, w, h): s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{panel}" fill-opacity="{op}" stroke="{mut}" stroke-opacity=".25"/>')
    def text(x, y, v, fill=ink, size=14, anchor="start"): s.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" text-anchor="{anchor}">{escape(str(v))}</text>')
    box(24, 24, 558, 180); box(598, 24, 558, 180)
    text(48, 56, "GITHUB.STATS", mut, 13); text(622, 56, "LANGUAGES", mut, 13)
    for i, (k, v) in enumerate(d["stats"]):
        text(48, 90 + i * 30, k); text(556, 90 + i * 30, v, c, 16, "end")
    for i, (k, v) in enumerate(d["langs"]):
        y = 80 + i * 25; text(622, y + 8, k, ink, 13)
        s.append(f'<rect x="770" y="{y}" width="{max(3, v * 2.9):.1f}" height="8" rx="4" fill="url(#g)"/>'); text(1132, y + 8, f"{v:.1f}%", mut, 13, "end")
    for x, key in ((48, "stats"), (622, "langs")):
        if not d[key]: text(x, 122, "Appears after the first workflow run", mut)
    box(24, 220, 1132, 140)
    for x, key, label in ((212, "total", "Total contributions"), (590, "current", "Current streak"), (968, "longest", "Longest streak")):
        text(x, 290, d[key], ink, 40, "middle"); text(x, 328, label, mut, 14, "middle")
    s.append(f'<circle cx="590" cy="276" r="40" fill="none" stroke="url(#g)" stroke-width="4"/><path d="M401 244V336M779 244V336" stroke="{mut}" stroke-opacity=".35"/>')
    box(24, 376, 1132, 260); text(590, 408, "CONTRIBUTION ACTIVITY · LAST 31 DAYS", mut, 13, "middle")
    top = max(5, max(n for _, n in d["days"])); pts = []
    for i, (day, n) in enumerate(d["days"]):
        x = 80 + i * 1050 / (len(d["days"]) - 1); y = 596 - n * 160 / top; pts.append((x, y))
        text(f"{x:.1f}", 620, day, mut, 11, "middle")
    for k in range(6):
        y = 596 - k * 32
        s.append(f'<path d="M80 {y}H1130" stroke="{mut}" stroke-opacity=".18" stroke-dasharray="3 4"/>'); text(66, y + 4, round(top * k / 5), mut, 11, "end")
    path = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m = (x0 + x1) / 2; path += f"C{m:.1f} {y0:.1f} {m:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
    s.append(f'<path d="{path}" fill="none" stroke="url(#g)" stroke-width="3"/>')
    s += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{ink}"/>' for x, y in pts]
    # the electron: one lap every 7 seconds at constant speed
    s.append(f'<g><circle r="13" fill="{b}" opacity=".25"/><circle r="6" fill="{b}" stroke="{ink}" stroke-width="2"/><animateMotion dur="7s" repeatCount="indefinite" path="{path}"/></g></svg>')
    open(name, "w").write("".join(s))

if os.environ.get("GITHUB_TOKEN"): data = live()
draw("stats-dark.svg", "#07111F", "#0F172A", "#F8FAFC", "#94A3B8", "#A78BFA", "#22D3EE", "#10B981", .75, data)
draw("stats-light.svg", "#F8FAFC", "#FFFFFF", "#0F172A", "#475569", "#2563EB", "#0891B2", "#059669", .8, data)
