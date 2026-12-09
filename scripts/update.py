"""Refresh the live parts of the profile: the "work" section strip and the "now" panel (latest commits, about, live stats).
Runs in .github/workflows/update.yml every 6 hours. Locally: GH_TOKEN=$(gh auth token) python3 scripts/update.py"""
import json, os, textwrap, urllib.request
from datetime import datetime, timezone
from html import escape

USER = "RajivRanganath"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ["GH_TOKEN"]
W, PAD = 1280, 58
FS, LH = 18, 29
CW = FS * 0.602  # monospace advance width
PALETTE = {"light": dict(bg="#f1f2f4", ink="#0e1116", mute="#5b6270", line="#c3c8d0", acc="#ff4f1a"),
           "dark": dict(bg="#0d1014", ink="#eceef1", mute="#8a919c", line="#3a414b", acc="#ff5a26")}
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


def gh(path, body=None):
    req = urllib.request.Request("https://api.github.com/" + path, json.dumps(body).encode() if body else None,
                                 {"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def day(iso):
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
            latest.append((r["name"], c["commit"]["message"].split("\n")[0], c["commit"]["author"]["date"]))
            break
    if len(latest) == 5:
        break
latest.sort(key=lambda l: l[2], reverse=True)
now = day(datetime.now(timezone.utc).isoformat())


# ---- drawing ----
def t(x, y, s, fill, anchor="start"):
    return f'<text x="{x:.0f}" y="{y:.0f}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'


def header(p, y, label, note):
    """Section header shared by every strip: accent label, hairline rule, note on the right."""
    lx = PAD + (len(label) + 1) * CW
    nx = W - PAD - (len(note) + 1) * CW
    return (t(PAD, y, label, p["acc"]) + t(W - PAD, y, note, p["mute"], "end") +
            f'<line class="draw" pathLength="1" x1="{lx:.0f}" x2="{nx:.0f}" y1="{y - 6}" y2="{y - 6}" stroke="{p["line"]}" stroke-width="1.5"/>')


MOTION = ("<style>.r{animation:in .6s cubic-bezier(.33,1,.68,1) both}@keyframes in{from{opacity:0;transform:translateY(8px)}}"
          ".draw{stroke-dasharray:1;animation:draw 1.2s cubic-bezier(.33,1,.68,1) both}@keyframes draw{from{stroke-dashoffset:1}}"
          "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>")


def svg(p, h, parts):
    """parts: list of svg snippets; each one fades up in turn once when the image loads (no loop, so it stays calm)."""
    body = "".join(f'<g class="r" style="animation-delay:{i * .045:.2f}s">{s}</g>' for i, s in enumerate(parts))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">{MOTION}'
            f'<rect width="100%" height="100%" fill="{p["bg"]}"/>'
            f'<g font-family="{FONT}" font-size="{FS}" xml:space="preserve">{body}</g></svg>\n')


def work(p):
    return svg(p, 92, [header(p, 58, "01 work", "every square and dot below is one real run from the linked repo")])


ABOUT = [("about", None), ("Role", "SDE Intern @ IDEN Systems"), ("Studying", "B.E. CSE, BNMIT Bengaluru"),
         ("Graduating", "May 2027"), ("Before", "AI research, IIT Kharagpur"), ("Open to", "SDE, forward-deployed, AI"),
         ("stack", None), ("Languages", "Python, TypeScript, SQL"), ("ML", "PyTorch"),
         ("Backend", "FastAPI, PostgreSQL, Docker"), ("Frontend", "Next.js"), ("Cloud", "basic AWS"),
         ("github, live", None), ("Contributions", f"{cc['contributionCalendar']['totalContributions']} in the last year", 1),
         ("Commits", f"{cc['totalCommitContributions']} in the last year", 1), ("Public repos", str(user["public_repos"]), 1)]


def now_panel(p):
    out = [header(p, 58, "02 now", f"refreshed {now}, every 6 hours")]
    # left: latest commits
    x, right, y = PAD, 640, 118
    out.append(t(x, y, "latest commits", p["mute"]))
    y += LH + 8
    for repo, msg, date in latest:
        out.append(t(x, y, repo, p["acc"]) + t(right, y, day(date), p["mute"], "end"))
        lines = textwrap.wrap(msg, 52)
        for i, ln in enumerate(lines[:2]):
            out.append(t(x, y + LH * (i + 1), ln + (" ..." if i == 1 and len(lines) > 2 else ""), p["ink"]))
        y += LH * (min(len(lines), 2) + 1) + 16
    left_h = y
    # right: about, stack, live stats
    x, y = 720, 118
    for row in ABOUT:
        key, val = row[0], row[1]
        if val is None:
            if y > 118:
                y += 12
            out.append(t(x, y, key, p["mute"]))
        else:
            dots = "." * (15 - len(key))
            out.append(f'<text x="{x}" y="{y}"><tspan fill="{p["mute"]}">{escape(key)} </tspan><tspan fill="{p["line"]}">{dots}</tspan> '
                       f'<tspan fill="{p["acc"] if len(row) > 2 else p["ink"]}">{escape(val)}</tspan></text>')
        y += LH
    return svg(p, max(left_h, y) + 30, out)


for theme, p in PALETTE.items():
    for name, fn in (("work", work), ("now", now_panel)):
        with open(os.path.join(ROOT, f"assets/{name}-{theme}.svg"), "w") as f:
            f.write(fn(p))
