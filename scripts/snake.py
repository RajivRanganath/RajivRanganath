"""Draws a bot-faced snake that eats the last year of contributions. Standard library only; runs in GitHub Actions.
Usage: GH_TOKEN=... python3 scripts/snake.py <user> <output folder>"""
import json, os, sys, urllib.request
from collections import deque

USER, OUT = sys.argv[1], sys.argv[2]
THEMES = {"light": dict(bg="#ffffff", ink="#1f2328", lv=("#eaeef2", "#b6dcfe", "#6cb6ff", "#218bff", "#0969da")),
          "dark": dict(bg="#0d1117", ink="#f0f6fc", lv=("#1b2129", "#143a66", "#1f5fa8", "#388bfd", "#79c0ff"))}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
STEP, REST, TAIL = .11, 2, 6  # seconds per square, pause before the loop, body length


def contributions():
    q = '{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionLevel}}}}}}' % USER
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(), {"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    with urllib.request.urlopen(req) as r:
        weeks = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [{d["weekday"]: LEVEL[d["contributionLevel"]] for d in w["contributionDays"]} for w in weeks]


def route(weeks):
    """Head positions, one per step: always go to the nearest food without crossing the body, then go home."""
    n = len(weeks)
    food = {(x, y) for x, w in enumerate(weeks) for y, v in w.items() if v}
    home = (-1, 3)
    path, eaten = [(-1 - k, 3) for k in range(TAIL, 0, -1)] + [home], {}

    def walk(goals, solid=True):
        start, body = path[-1], set(path[-TAIL:-1]) if solid else set()
        seen, queue = {start: None}, deque([start])
        while queue:
            cur = queue.popleft()
            if cur in goals and cur != start:
                steps = []
                while cur != start:
                    steps.append(cur); cur = seen[cur]
                return steps[::-1]
            for dx, dy in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt not in seen and nxt not in body and -1 <= nxt[0] <= n and 0 <= nxt[1] <= 6:
                    seen[nxt] = cur; queue.append(nxt)
        return walk(goals, False) if solid else None  # boxed in: slip over the tail

    while food:
        steps = walk(food)
        if not steps:
            break
        for c in steps:
            path.append(c)
            if c in food:
                food.discard(c); eaten[c] = len(path) - 1
    while path[-1][0] < n:  # leave on the right
        steps = walk({(n, y) for y in range(-1, 8)})
        if not steps:
            break
        path += steps
    x, y = path[-1]
    path += [(x + k, y) for k in range(1, TAIL + 3)]
    return path, eaten


def draw(weeks, p, width):
    n, pitch = len(weeks), width / (len(weeks) + 1.3)  # the margin leaves room for the head
    cell, top = pitch * .78, pitch * 1.2
    height = pitch * 9.4
    cx, cy = lambda x: (x + 1.15) * pitch, lambda y: top + (y + .5) * pitch
    path, eaten = route(weeks)
    T = len(path) * STEP + REST
    css, out = [], []
    for x, w in enumerate(weeks):
        for y, v in w.items():
            a = f'x="{cx(x) - cell / 2:.1f}" y="{cy(y) - cell / 2:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="{cell * .3:.1f}"'
            out.append(f'<rect {a} fill="{p["lv"][0]}"/>')
            if (x, y) in eaten:
                t = eaten[(x, y)] * STEP / T * 100
                k = f"e{x}_{y}"
                css.append(f"@keyframes {k}{{0%,{t:.2f}%{{fill-opacity:1}}{t + .25:.2f}%,97%{{fill-opacity:0}}100%{{fill-opacity:1}}}}.{k}{{animation-name:{k}}}")
                out.append(f'<rect class="f {k}" {a} fill="{p["lv"][v]}"/>')
    # drop the points in the middle of straight runs; keep their timing
    keep = [i for i in range(len(path)) if i in (0, len(path) - 1) or
            (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])]
    values = ";".join(f"{cx(path[i][0]):.1f} {cy(path[i][1]):.1f}" for i in keep + [keep[-1]])
    times = ";".join(f"{i * STEP / T:.5f}" for i in keep) + ";1"
    move = lambda lag: (f'<animateTransform attributeName="transform" type="translate" dur="{T:.2f}s" begin="{lag:.3f}s" repeatCount="indefinite" '
                        f'values="{values}" keyTimes="{times}"/>')
    off = f'transform="translate({-9 * pitch:.0f} 0)"'
    body = ""
    for k in range(TAIL * 4 - 4, 0, -1):  # four overlapping pieces per square, thinner toward the tail
        r = pitch * (.6 - .016 * k)
        body += f'<g {off}><circle r="{r:.1f}" fill="{p["ink"]}"/>{move(k * STEP / 4)}</g>'
    s = pitch * 2.1
    turn = []
    for a, b in zip(keep, keep[1:]):
        dx, dy = path[b][0] - path[a][0], path[b][1] - path[a][1]
        turn.append((a * STEP / T, f"{(dx > 0) - (dx < 0)} {(dy > 0) - (dy < 0)}"))
    look = ";".join(" ".join(f"{float(v) * s * m:.1f}" for v, m in zip(d.split(), (.13, .12))) for _, d in turn)
    eye = "".join(f'<rect class="b" x="{q * .17 * s - .065 * s:.1f}" y="{-.15 * s:.1f}" width="{.13 * s:.1f}" height="{.28 * s:.1f}" rx="{.065 * s:.1f}" fill="{p["bg"]}"/>' for q in (-1, 1))
    head = (f'<g {off}><rect x="{-s / 2:.1f}" y="{-.46 * s:.1f}" width="{s:.1f}" height="{.92 * s:.1f}" rx="{.32 * s:.1f}" fill="{p["ink"]}" stroke="{p["bg"]}" stroke-width="{pitch * .1:.1f}"/>'
            f'<g>{eye}<animateTransform attributeName="transform" type="translate" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" values="{look}" keyTimes="{";".join(f"{t:.5f}" for t, _ in turn)}"/></g>{move(0)}</g>')
    style = (f".f{{animation:{T:.2f}s linear infinite}}{''.join(css)}"
             ".b{animation:b 3.4s infinite;transform-box:fill-box;transform-origin:center}@keyframes b{0%,92%,100%{transform:none}96%{transform:scaleY(.1)}}"
             "@media (prefers-reduced-motion:reduce){*{animation:none!important}.go{display:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}" viewBox="0 0 {width} {height:.0f}">'
            f'<style>{style}</style>{"".join(out)}<g class="go">{body}{head}</g></svg>\n')


os.makedirs(OUT, exist_ok=True)
weeks = contributions()
for theme, p in THEMES.items():
    for name, data, width in ((f"snake-{theme}", weeks, 1280), (f"snake-phone-{theme}", weeks[-26:], 640)):
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(draw(data, p, width))
