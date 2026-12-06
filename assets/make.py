"""Regenerate the profile README images: python3 assets/make.py (from the repo root).

Edit PROJECTS below to change a card, then rerun and commit the SVGs.
Satoshi is embedded (Fontshare Free Font License allows web embedding).
"""
import base64
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
FONTS = Path.home() / "Desktop/portfolio/assets/fonts"

BG, PANEL, LINE = "#131413", "#1b1c1a", "#2a2b28"
INK, MUTE, ACC = "#ecece7", "#9a9b94", "#ff6b5e"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def font_css():
    css = ""
    for weight, name in ((400, "Regular"), (700, "Bold")):
        b64 = base64.b64encode((FONTS / f"Satoshi-{name}.woff2").read_bytes()).decode()
        css += (f"@font-face{{font-family:S;font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return css


FONT_CSS = font_css()


def svg(w, h, body, extra_css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"<style>{FONT_CSS}text{{font-family:S,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}"
            f".m{{font-family:{MONO}}}{extra_css}</style>{body}</svg>")


def header():
    w, h = 1200, 360
    # deterministic starfield
    stars, seed = [], 7
    for i in range(70):
        seed = (seed * 1103515245 + 12345) % 2**31
        x, y = seed % w, (seed // w) % h
        r = 0.6 + (i % 3) * 0.4
        delay = (i % 9) * 0.6
        stars.append(f'<circle class="tw" style="animation-delay:{delay}s" cx="{x}" cy="{y}" r="{r}" fill="{INK}"/>')
    orbit = "M 774 252 A 200 70 -12 1 1 1166 168 A 200 70 -12 1 1 774 252"
    body = f'''
<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>
<g opacity=".55">{"".join(stars)}</g>
<path d="{orbit}" fill="none" stroke="{LINE}" stroke-width="1.5"/>
<path d="M 823 241 A 150 45 -12 1 1 1117 179" fill="none" stroke="{LINE}" stroke-width="1" stroke-dasharray="3 6"/>
<circle cx="970" cy="210" r="46" fill="{PANEL}" stroke="{LINE}"/>
<circle cx="970" cy="210" r="46" fill="none" stroke="{ACC}" stroke-opacity=".25" stroke-width="10"/>
<circle r="6" fill="{ACC}"><animateMotion dur="14s" repeatCount="indefinite" path="{orbit}"/></circle>
<circle r="14" fill="{ACC}" opacity=".18"><animateMotion dur="14s" repeatCount="indefinite" path="{orbit}"/></circle>
<text x="64" y="92" class="m" font-size="15" letter-spacing="3" fill="{ACC}">AI ENGINEER  /  BENGALURU</text>
<text x="60" y="178" font-size="76" font-weight="700" fill="{INK}" letter-spacing="-2">Rajiv Ranganath</text>
<text x="64" y="232" font-size="25" fill="{INK}">I build AI systems, then check whether they actually work.</text>
<text x="64" y="268" font-size="19" fill="{MUTE}">Preregistered experiments, hidden checks, and gates that stop</text>
<text x="64" y="294" font-size="19" fill="{MUTE}">a model from closing anything it cannot prove.</text>
'''
    css = (".tw{animation:tw 5.4s ease-in-out infinite}"
           "@keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}")
    return svg(w, h, body, css)


PROJECTS = [
    # file, kicker, title, description lines, metric, metric caption lines, stack
    ("marl", "MULTI-AGENT RL", "FinalYearProject-MARL",
     ["Learned sensor scheduling vs simple rules.", "Preregistered and seed-locked."],
     "+47.1", ["QMIX over the best rule at 32 nodes", "95% CI 37.3 to 56.8, 30 of 30 seeds"],
     ["PyTorch", "QMIX", "PettingZoo"]),
    ("ledgerguard", "AI FINANCE CONTROL", "LedgerGuard",
     ["Reconciliation where an Evidence Gate", "re-proves every AI hypothesis first."],
     "25 to 0", ["wrong-linkage auto-closes, of 30,", "without the gate vs with it"],
     ["Python", "FastAPI", "LLMs"]),
    ("handover", "AGENT EVALUATION", "Cold Handover",
     ["Can a fresh AI agent take over a project", "from only what was left behind?"],
     "20 / 20", ["attempts passed hidden checks", "across 4 tasks, no help allowed"],
     ["Claude Code", "Hidden tests", "Live demo"]),
    ("recallrelay", "PAYMENTS RELIABILITY", "RecallRelay",
     ["Recall refunds that survive a lost", "payment response. AI proposes, a person approves."],
     "20 / 22", ["label fields read right on unseen photos;", "no unaffected unit became eligible"],
     ["Python", "PayPal sandbox", "Webhooks"]),
    ("orbit", "SPACE SITUATIONAL AWARENESS", "Orbit Guard",
     ["Space-debris tracking: GNN/JPDA association,", "EKF orbit determination, SGP4, 3D UI."],
     "+6.7 pts", ["JPDA over GNN in heavy clutter", "95% CI 5.9 to 7.4, seeded rerun"],
     ["Python", "Kalman filters", "Three.js"]),
    ("console", "REALTIME SYSTEMS", "Agent Console",
     ["WebSocket protocol engine outside React:", "buffering, heartbeats, reconnect, resume."],
     "0 dupes", ["out-of-order, gapped and replayed frames", "land once, in order (tested)"],
     ["TypeScript", "Next.js", "WebSockets"]),
]


def card(kicker, title, desc, metric, cap, stack):
    w, h = 600, 330
    t = escape
    chips, x = "", 32
    for s in stack:
        cw = 18 + len(s) * 8.4
        chips += (f'<rect x="{x}" y="270" width="{cw:.0f}" height="30" rx="15" fill="none" stroke="{LINE}"/>'
                  f'<text x="{x + cw / 2:.0f}" y="290" class="m" font-size="13" fill="{MUTE}" text-anchor="middle">{t(s)}</text>')
        x += cw + 10
    body = f'''
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="{BG}" stroke="{LINE}"/>
<rect x="32" y="32" width="8" height="8" rx="2" fill="{ACC}"/>
<text x="50" y="41" class="m" font-size="13" letter-spacing="2" fill="{MUTE}">{t(kicker)}</text>
<text x="32" y="86" font-size="32" font-weight="700" fill="{INK}" letter-spacing="-.5">{t(title)}</text>
<text x="32" y="120" font-size="17" fill="{MUTE}">{t(desc[0])}</text>
<text x="32" y="144" font-size="17" fill="{MUTE}">{t(desc[1])}</text>
<line x1="32" y1="170" x2="{w - 32}" y2="170" stroke="{LINE}"/>
<text x="32" y="232" font-size="52" font-weight="700" fill="{ACC}" letter-spacing="-1">{t(metric)}</text>
<text x="{w - 32}" y="208" font-size="15" fill="{INK}" text-anchor="end">{t(cap[0])}</text>
<text x="{w - 32}" y="230" font-size="15" fill="{MUTE}" text-anchor="end">{t(cap[1])}</text>
{chips}
'''
    return svg(w, h, body)


if __name__ == "__main__":
    (HERE / "header.svg").write_text(header())
    for f, *rest in PROJECTS:
        (HERE / f"{f}.svg").write_text(card(*rest))
    assert all((HERE / f"{p[0]}.svg").stat().st_size > 1000 for p in PROJECTS)
    print("wrote header +", len(PROJECTS), "cards")
