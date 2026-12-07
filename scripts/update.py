"""Refresh the live parts of the profile: the info card SVGs and the Latest list in README.md.
Runs in .github/workflows/update.yml every 6 hours. Locally: GH_TOKEN=$(gh auth token) python3 scripts/update.py"""
import json, os, re, urllib.request
from datetime import datetime, timezone
from html import escape

USER = "RajivRanganath"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ["GH_TOKEN"]


def gh(path, body=None):
    req = urllib.request.Request("https://api.github.com/" + path, json.dumps(body).encode() if body else None,
                                 {"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def fmt_date(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {d:%b %Y}"


# ---- data ----
user = gh(f"users/{USER}")
Q = "{user(login:\"%s\"){contributionsCollection{totalCommitContributions contributionCalendar{totalContributions}}}}" % USER
cc = gh("graphql", {"query": Q})["data"]["user"]["contributionsCollection"]
repos = [r for r in gh(f"users/{USER}/repos?per_page=100&sort=pushed") if not r["fork"] and r["name"] != USER]

latest = []
for r in repos[:8]:
    for c in gh(f"repos/{USER}/{r['name']}/commits?per_page=5"):
        if len(c["parents"]) <= 1:  # skip merge commits
            latest.append((r["name"], c["commit"]["message"].split("\n")[0], c["html_url"], c["commit"]["author"]["date"]))
            break
    if len(latest) == 5:
        break

latest.sort(key=lambda l: l[3], reverse=True)

# ---- card ----
KEY_W, ROW_W = 20, 66
ROWS = [
    ("h", "rajiv@ranganath"),
    ("Role", "SDE Intern @ IDEN Systems"),
    ("Studying", "B.E. Computer Science, BNMIT Bengaluru"),
    ("Graduating", "May 2027"),
    ("Before", "AI research intern, IIT Kharagpur"),
    ("Open to", "SDE, forward-deployed and AI roles"),
    ("", ""),
    ("Languages", "Python, TypeScript, SQL"),
    ("Stack", "PyTorch, FastAPI, PostgreSQL, Next.js, Docker"),
    ("Cloud", "basic AWS (EC2, S3, Lambda)"),
    ("h", "contact"),
    ("Portfolio", "rajivranganath.github.io"),
    ("LinkedIn", "in/rajiv-ranganath-8b0bb1285"),
    ("Email", "rajivranganath3@gmail.com"),
    ("h", "github, live"),
    ("Contributions", f"{cc['contributionCalendar']['totalContributions']} in the last year", 1),
    ("Commits", f"{cc['totalCommitContributions']} in the last year", 1),
    ("Public repos", str(user["public_repos"]), 1),
    ("Refreshed", fmt_date(datetime.now(timezone.utc).isoformat())),
]
R = ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"]
RR = [a + "." + a for a in R]  # 11x7 grid, one square per cell like the posters
PALETTE = {"light": dict(bg="#f1f2f4", ink="#0e1116", mute="#5b6270", line="#c3c8d0", acc="#ff4f1a"),
           "dark": dict(bg="#0d1014", ink="#eceef1", mute="#8a919c", line="#3a414b", acc="#ff5a26")}


def card(p):
    fs, lh, x, y0 = 18, 29, 520, 70
    out = []
    y = y0
    for row in ROWS:
        key, val = row[0], row[1]
        if key == "h":
            if y > y0:
                y += 14
            rule = "─" * (ROW_W - len(val) - 1)
            out.append(f'<text x="{x}" y="{y}"><tspan fill="{p["acc"]}">{escape(val)}</tspan> <tspan fill="{p["line"]}">{rule}</tspan></text>')
        elif key:
            dots = "." * (KEY_W - len(key) - 2)
            vfill = p["acc"] if len(row) > 2 else p["ink"]
            out.append(f'<text x="{x}" y="{y}"><tspan fill="{p["mute"]}">{escape(key)}</tspan> <tspan fill="{p["line"]}">{dots}</tspan> '
                       f'<tspan fill="{vfill}">{escape(val)}</tspan></text>')
        y += lh
    h = y + 40
    sz, gap = 30, 7
    top = (h - len(RR) * (sz + gap) + gap) / 2
    rr = "".join(f'<rect x="{58 + c * (sz + gap)}" y="{top + r * (sz + gap):.0f}" width="{sz}" height="{sz}" '
                 + (f'fill="{p["acc"]}"/>' if ch == "#" else f'fill="none" stroke="{p["line"]}" stroke-width="2"/>')
                 for r, line in enumerate(RR) for c, ch in enumerate(line))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="{h}" viewBox="0 0 1280 {h}">'
            f'<rect width="100%" height="100%" fill="{p["bg"]}"/>'
            f'<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'Liberation Mono\',monospace" font-size="{fs}" xml:space="preserve">'
            f'{rr}{"".join(out)}</g></svg>\n')


for theme, p in PALETTE.items():
    with open(os.path.join(ROOT, f"assets/card-{theme}.svg"), "w") as f:
        f.write(card(p))

# ---- README Latest block ----
md = "\n".join(f"- **[{n}](https://github.com/{USER}/{n})** &nbsp;[{escape(m[:90]).replace("[", "(").replace("]", ")")}]({u}) <sub>{fmt_date(d)}</sub>"
               for n, m, u, d in latest)
path = os.path.join(ROOT, "README.md")
readme = open(path).read()
new = re.sub(r"(<!-- latest:start -->).*?(<!-- latest:end -->)", lambda m: f"{m[1]}\n{md}\n{m[2]}", readme, flags=re.S)
assert new.count("<!-- latest:start -->") == 1, "Latest markers missing from README.md"
open(path, "w").write(new)
