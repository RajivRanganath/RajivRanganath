"""Profile artwork: a cast of small bots acts out each project. Wide and phone versions, light and dark.
Grey is unchecked, blue is checked, coral is the problem being caught.
Text is outlined so it looks the same everywhere (macOS build):
  pip install fonttools uharfbuzz && python3 assets/src/bots.py
"""
import math, os, re
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTCollection

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SYS = "/System/Library/Fonts/"
THEMES = {"light": dict(bg="#ffffff", ink="#1f2328", mute="#59636e", idle="#8c959f", line="#d1d9e0", a="#0969da", at="#ddf4ff", b="#e5484d"),
          "dark": dict(bg="#0d1117", ink="#f0f6fc", mute="#9198a1", idle="#6e7681", line="#30363d", a="#58a6ff", at="#13294b", b="#ff7b72")}
SMOOTH, POP, FALL = "cubic-bezier(.65,0,.35,1)", "cubic-bezier(.34,1.56,.64,1)", "cubic-bezier(.5,0,.9,.6)"


# ---------- type ----------
class Font:
    def __init__(self, file, full):
        fonts = TTCollection(SYS + file).fonts
        i = next(k for k, f in enumerate(fonts) if f["name"].getDebugName(4) == full)
        self.tt, self.gs = fonts[i], fonts[i].getGlyphSet()
        self.up = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(SYS + file), i))

    def shape(self, text, track=0):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(self.hb, buf)
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.0f}")
            self.gs[self.tt.getGlyphName(info.codepoint)].draw(pen)
            out.append((x, pen.getCommands()))
            x += pos.x_advance + track * self.up
        return out, x

    def width(self, text, size, track=0):
        return self.shape(text, track)[1] * size / self.up

    def draw(self, text, x, y, size, color, track=0, dots=None):
        """dots: class names (look, blink). The dots of j and i become a pair of eyes."""
        s, out = size / self.up, []
        for gx, d in self.shape(text, track)[0]:
            subs = re.findall(r"M[^M]+", d)
            if dots and len(subs) == 2 and gx < self.shape("Rajiv", track)[1]:
                low = lambda c: min(float(v) for v in re.findall(r"[-\d.]+", c)[1::2])
                subs.sort(key=low)
                if low(subs[1]) > .5 * self.up:  # a real dot, above the letter
                    out.append(f'<g transform="translate({gx:.0f})"><path d="{subs[0]}"/><g class="{dots[0]}"><path class="{dots[1]}" d="{subs[1]}"/></g></g>')
                    continue
            if d:
                out.append(f'<path transform="translate({gx:.0f})" d="{d}"/>')
        return f'<g fill="{color}" transform="translate({x} {y}) scale({s:.5f} {-s:.5f})">{"".join(out)}</g>'

    def para(self, text, x, y, size, color, width, lh=1.36):
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and self.width(trial, size) > width:
                lines.append(cur); cur = word
            else:
                cur = trial
        return "".join(self.draw(t, x, y + i * lh * size, size, color) for i, t in enumerate(lines + [cur]))


HEAD, BODY = Font("Avenir Next.ttc", "Avenir Next Demi Bold"), Font("HelveticaNeue.ttc", "Helvetica Neue")


# ---------- motion ----------
class Sheet:
    def __init__(self):
        self.css, self.n = [], 0

    def kf(self, T, frames, ease=SMOOTH, delay=0, center=False):
        """frames: [(second, css)]; holds the first and last frame outside the range. Returns a class name."""
        self.n += 1
        c = f"k{self.n}"
        pts = [(0, frames[0][1])] + frames + [(T, frames[-1][1])]
        body = "".join(f"{max(0, min(100, t / T * 100)):.2f}%{{{d}}}" for t, d in pts)
        box = "transform-box:fill-box;transform-origin:center;" if center else ""
        self.css.append(f".{c}{{{box}animation:{c} {T:g}s {ease} {delay:.2f}s infinite both}}@keyframes {c}{{{body}}}")
        return c

    def show(self, T, spans, fade=.12):
        """Visible only during spans [(from, to)]."""
        fr = []
        for a, b in spans:
            fr += ([(a - fade, "opacity:0")] if a > 0 else []) + [(a, "opacity:1"), (b, "opacity:1")] + ([(b + fade, "opacity:0")] if b < T else [])
        if spans[0][0] > 0: fr.insert(0, (0, "opacity:0"))
        return self.kf(T, fr, "linear")


def g(cls, inner, attr=""):
    return f'<g{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}{" " + attr if attr else ""}>{inner}</g>'


def at(x, y, inner, more=""):
    return f'<g transform="translate({x:g} {y:g}){more}">{inner}</g>'


def T_(x=0, y=0, r=0, sx=1, sy=1):
    return f"transform:translate({x:g}px,{y:g}px) rotate({r:g}deg) scale({sx:g},{sy:g})"


def sample(path):
    """Polyline points of an absolute M/L/H/V/C/Q path."""
    toks = re.findall(r"[MLHVCQ]|-?[\d.]+", path)
    pts, i, cmd = [], 0, ""
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
        n = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4}[cmd]
        a = [float(v) for v in toks[i:i + n]]; i += n
        x0, y0 = pts[-1] if pts else (0, 0)
        if cmd in "ML": pts.append((a[0], a[1]))
        elif cmd == "H": pts.append((a[0], y0))
        elif cmd == "V": pts.append((x0, a[0]))
        else:
            c = [(x0, y0)] + list(zip(a[::2], a[1::2])); m = len(c) - 1
            for k in range(1, 41):
                t = k / 40
                pts.append(tuple(sum(math.comb(m, j) * (1 - t) ** (m - j) * t ** j * c[j][q] for j in range(m + 1)) for q in (0, 1)))
    return pts


def length(path):
    p = sample(path)
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def ride(inner, path, T, begin, keys, extra=""):
    """Follow path; keys: [(second, fraction)]; loops every T seconds."""
    keys = [(0, keys[0][1])] + [k for k in keys if k[0] > 0] + [(T, keys[-1][1])]
    kt, kp = ";".join(f"{t / T:.4f}" for t, _ in keys), ";".join(f"{f:.4f}" for _, f in keys)
    return (f'<g class="go">{inner}<animateMotion path="{path}" dur="{T:g}s" begin="{begin:.2f}s" repeatCount="indefinite" '
            f'calcMode="linear" keyTimes="{kt}" keyPoints="{kp}"/></g>')


def switch(attr, T, begin, steps):
    """Discrete SMIL change: steps [(second, value)], first at 0."""
    return (f'<animate attributeName="{attr}" dur="{T:g}s" begin="{begin:.2f}s" repeatCount="indefinite" calcMode="discrete" '
            f'values="{";".join(str(v) for _, v in steps)}" keyTimes="{";".join(f"{t / T:.4f}" for t, _ in steps)}"/>')


# ---------- the bot ----------
def eyes(s, c, kind="open"):
    if kind == "open":
        return "".join(f'<rect x="{k * .17 * s - .06 * s:.1f}" y="{-.16 * s:.1f}" width="{.12 * s:.1f}" height="{.26 * s:.1f}" rx="{.06 * s:.1f}" fill="{c}"/>' for k in (-1, 1))
    d = {"shut": "M{l} {y0}Q{m} {y2} {r} {y0}", "happy": "M{l} {y2}Q{m} {y1} {r} {y2}", "x": "M{l} {y1}L{r} {y2}M{r} {y1}L{l} {y2}"}[kind]
    out = ""
    for k in (-1, 1):
        m = k * .18 * s
        out += d.format(l=f"{m - .08 * s:.1f}", r=f"{m + .08 * s:.1f}", m=f"{m:.1f}", y0=f"{-.02 * s:.1f}", y1=f"{-.14 * s:.1f}", y2=f"{.04 * s:.1f}")
    return f'<path d="{out}" fill="none" stroke="{c}" stroke-width="{.065 * s:.1f}" stroke-linecap="round"/>'


def body(s, fill, stroke=None, sw=5, more=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{-s / 2:g}" y="{-.46 * s:g}" width="{s:g}" height="{.92 * s:g}" rx="{.32 * s:g}" fill="{fill}"{st}' + (f'>{more}</rect>' if more else "/>")


def tick(s, c, w):
    return f'<path d="M{-.5 * s:g} {.02 * s:g}L{-.12 * s:g} {.38 * s:g}L{.52 * s:g} {-.36 * s:g}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def badge(p, r):
    return f'<circle r="{r}" fill="{p["a"]}" stroke="{p["bg"]}" stroke-width="6"/>' + tick(r * .9, p["bg"], 6)


def shelf(p, y, w=210):
    return f'<rect x="{-w}" y="{y}" width="{2 * w}" height="8" rx="4" fill="{p["line"]}"/>'


# ---------- the five scenes, each about 420 x 200 around 0,0 ----------
def ledger(p, s):
    """A bouncer bot checks payments. Two pass, the third is thrown out."""
    T, out = 7.2, [shelf(p, 82)]
    card = lambda c, mark: f'<rect x="-30" y="-20" width="60" height="40" rx="8" fill="{c}"/>' + mark
    lines = f'<path d="M-16 -5H16M-16 7H4" stroke="{p["bg"]}" stroke-width="5" stroke-linecap="round"/>'
    cross = f'<path d="M-8 -8L8 8M8 -8L-8 8" stroke="{p["bg"]}" stroke-width="6" stroke-linecap="round"/>'
    for i in range(3):
        t, bad = i * 2.4, i == 2
        came = s.kf(T, [(t, T_(-205) + ";opacity:0"), (t + .2, T_(-185) + ";opacity:1"), (t + .8, T_() + ";opacity:1"), (t + 1.25, T_() + ";opacity:1"), (t + 1.3, T_() + ";opacity:0")])
        out.append(at(0, 62, g(came, card(p["idle"], lines), 'opacity="0"')))
        if bad:
            path = [(t + 1.25, T_() + ";opacity:0"), (t + 1.3, T_() + ";opacity:1"), (t + 1.5, T_() + ";opacity:1;animation-timing-function:cubic-bezier(.2,.6,.5,1)"),
                    (t + 1.85, T_(-110, -110, -200) + ";opacity:1;animation-timing-function:cubic-bezier(.5,0,.8,.4)"), (t + 2.3, T_(-215, 50, -420) + ";opacity:0")]
        else:
            path = [(t + 1.25, T_() + ";opacity:0"), (t + 1.3, T_() + ";opacity:1"), (t + 1.55, T_() + ";opacity:1"), (t + 2.2, T_(185) + ";opacity:1"), (t + 2.38, T_(205) + ";opacity:0")]
        out.append(at(0, 62, g(s.kf(T, path), card(p["b"] if bad else p["a"], cross if bad else tick(22, p["bg"], 6)), 'opacity="0"')))
    nod, look = [], []
    for i in range(3):
        t = i * 2.4
        nod += [(t + .95, T_()), (t + 1.2, T_(0, 10, 0, 1.06, .9)), (t + 1.5, T_(0, -7 if i == 2 else 0, 0, .97, 1.05)), (t + 1.75, T_())]
        look += [(t + .1, T_(-13, 4)), (t + .75, T_(0, 12)), (t + 1.5, T_(0, 12)), (t + 1.9, T_(-13 if i == 2 else 13, 2)), (t + 2.3, T_(-13, 4))]
    mad = s.show(T, [(6.02, 7.0)], .06)
    brow = f'<path d="M-32 -34L-8 -24M32 -34L8 -24" stroke="{p["bg"]}" stroke-width="7" stroke-linecap="round"/>'
    face = body(112, p["ink"]) + g(mad, body(112, p["b"]), 'opacity="0"') + g(s.kf(T, look), eyes(112, p["bg"])) + g(mad, brow, 'opacity="0"')
    out.append(at(0, -28, g(s.kf(T, nod, center=True), face)))
    return "".join(out)


def handover(p, s):
    """The old bot falls asleep, its notes slide over, the new one wakes up and gets going."""
    T = 7.2
    asleep = body(104, p["bg"], p["line"]) + eyes(104, p["idle"], "shut")
    old = s.show(T, [(0, 1.1), (6.9, T)], .2)
    new = s.kf(T, [(0, "opacity:0"), (3.2, "opacity:0"), (3.35, "opacity:1"), (6.6, "opacity:1"), (6.85, "opacity:0")], "linear")
    hop = s.kf(T, [(3.2, T_()), (3.4, T_(0, 5, 0, 1.08, .88)), (3.65, T_(0, -30, 0, .95, 1.06)), (3.95, T_(0, 4, 0, 1.06, .92)), (4.15, T_())], center=True)
    blink = [(t + d, f"transform:scaleY({v})") for t in (4.7, 5.6) for d, v in ((0, 1), (.08, .1), (.18, 1))]
    doze = s.kf(T, [(0, T_()), (1.0, T_()), (1.4, T_(0, 5, 0, 1.03, .94)), (2.4, T_()), (3.4, T_(0, 5, 0, 1.03, .94)), (4.4, T_()), (5.4, T_(0, 5, 0, 1.03, .94)), (6.6, T_())], center=True)
    doc = s.kf(T, [(1.3, T_(-130)), (1.45, T_(-130)), (2.15, T_(0, -20, 6)), (2.8, T_(130))])
    page = (f'<rect x="-27" y="-34" width="54" height="68" rx="8" fill="{p["bg"]}" stroke="{p["a"]}" stroke-width="5"/>'
            f'<path d="M-13 -14H13M-13 0H13M-13 14H3" stroke="{p["a"]}" stroke-width="5" stroke-linecap="round"/>')
    zs = ""
    for k in range(2):
        z = s.kf(T, [(t, v) for b in (1.7 + k * .6, 3.7 + k * .6) for t, v in ((b, T_(0, 0, 0, .5, .5) + ";opacity:0"), (b + .4, T_(8, -14, 0, .8, .8) + ";opacity:1"), (b + 1.3, T_(22, -44) + ";opacity:0"))], "linear")
        zs += at(-92, -44, g(z, f'<path d="M0 -14H15L0 4H15" fill="none" stroke="{p["idle"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>', 'opacity="0"'))
    pop = s.kf(T, [(4.1, "transform:scale(0)"), (4.4, "transform:scale(1.15)"), (4.6, "transform:none"), (6.6, "transform:none"), (6.8, "transform:scale(0)")], center=True)
    return (shelf(p, 60) + g(doc, page) + at(-130, 12, g(doze, asleep + g(old, body(104, p["idle"]) + eyes(104, p["bg"]), 'opacity="0"'))) + zs
            + at(130, 12, g(hop, asleep + g(new, body(104, p["a"]) + g(s.kf(T, blink, center=True), eyes(104, p["bg"]))) + at(48, -40, g(pop, badge(p, 22))))))


def orbit(p, s):
    """A planet keeps watch while two satellites circle it, and panics when they nearly touch."""
    T, A, B, th = 5, 200, 44, math.radians(17)
    pts = []
    for k in range(361):
        t = k * math.tau / 360
        u, v = A * math.cos(t), B * math.sin(t)
        pts.append((u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th)))
    cum = [0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + math.dist(a, b))
    k0 = next(k for k in range(5, 180) if pts[k][0] <= 0)
    f, y0 = cum[k0] / cum[-1], pts[k0][1]
    P = lambda sgn, a=0, b=360, st=4: "M" + "L".join(f"{sgn * x:.1f} {y:.1f}" for x, y in pts[a:b + 1:st])
    ring = lambda a, b: "".join(f'<path d="{P(sg, a, b)}" fill="none" stroke="{p["line"]}" stroke-width="4"/>' for sg in (1, -1))
    front = back = ""
    for sg, d in ((1, -T), (-1, -T + .17)):
        for n in range(4):  # the satellite and its fading tail
            b0, r = d + n * .07, (12, 7, 5, 3.5)[n]
            col = switch("fill", T, b0, [(0, p["a"]), (f * T - .42, p["b"]), (f * T + .42, p["a"])])
            mv = lambda extra: ride(f'<circle r="{r}" fill="{p["a"]}" fill-opacity="{(1, .55, .35, .2)[n]}">{col}{extra}</circle>', P(sg), T, b0, [(0, 0), (T, 1)])
            back += mv("")
            front += mv(switch("opacity", T, b0, [(0, 1), (T / 2, 0)]))
    t0 = f * T + .08
    ping = s.kf(T, [(t0 - .12, "opacity:0;transform:scale(.3)"), (t0, "opacity:1;transform:scale(.5)"), (t0 + .8, "opacity:0;transform:scale(1.7)")], "ease-out", center=True)
    wide = s.kf(T, [(0, T_(0, -8)), (t0 - .5, T_(0, 2)), (t0 - .1, T_(0, 2, 0, 1.15, 1.35)), (t0 + .5, T_(0, 2, 0, 1.15, 1.35)), (t0 + .8, T_(-12, -6)), (t0 + 1.7, T_(-12, -6)), (t0 + 1.8, T_(-6, -8, 0, 1, .1)), (t0 + 1.9, T_(12, -6)), (t0 + 2.9, T_(12, -6)), (T, T_(0, -8))], center=True)
    shake = s.kf(T, [(t0 - .05, T_())] + [(t0 + .07 * i, T_(4 if i % 2 else -4)) for i in range(1, 7)] + [(t0 + .5, T_())], "linear")
    planet = (f'<clipPath id="pl"><circle r="66"/></clipPath><circle r="66" fill="{p["ink"]}"/><g clip-path="url(#pl)" fill="{p["mute"]}" opacity=".45">'
              f'<path d="M22 -70A82 82 0 0 1 22 70H90V-70Z"/></g>' + at(-4, -18, g(wide, eyes(104, p["bg"]))))
    return (ring(180, 360) + back + g(shake, planet) + ring(0, 180) + front
            + f'<circle class="{ping}" opacity="0" cy="{y0:.0f}" r="34" fill="none" stroke="{p["b"]}" stroke-width="7"/>')


def recall(p, s):
    """A bot peeks over a product label and reads the code; then the approval lands."""
    T, bars = 6, ((0, 9), (15, 5), (26, 13), (46, 5), (57, 9), (73, 5), (84, 13), (104, 7), (117, 11), (134, 5), (145, 9))
    code = "".join(f'<rect x="{-77 + x}" y="-12" width="{w}" height="56" rx="2"/>' for x, w in bars)
    up = s.kf(T, [(0, T_(0, 88)), (.2, T_(0, 88)), (.7, T_(0, -4)), (.9, T_()), (3.2, T_()), (3.4, T_(0, 6)), (3.65, T_(0, -7)), (3.95, T_()), (5.5, T_()), (5.9, T_(0, 88))])
    look = s.kf(T, [(0, T_(0, 4)), (.9, T_(-13, 9)), (1.1, T_(-13, 9)), (2.9, T_(13, 9)), (3.1, T_(0, 2))], "linear")
    glad, sees = s.show(T, [(3.2, 5.9)], .05), s.show(T, [(0, 3.15)], .05)
    scan = s.kf(T, [(.9, "transform:translateX(-104px);opacity:0"), (1.1, "transform:translateX(-92px);opacity:1"), (2.9, "transform:translateX(92px);opacity:1"), (3.1, "transform:translateX(104px);opacity:0")], "linear")
    fill = s.kf(T, [(0, "transform:translateX(-184px);opacity:1"), (1.1, "transform:translateX(-184px);opacity:1"), (2.9, "transform:none;opacity:1"), (5.5, "transform:none;opacity:1"), (5.8, "transform:none;opacity:0"), (5.82, "transform:translateX(-184px);opacity:0")], "linear")
    pop = s.kf(T, [(3.3, "transform:scale(0)"), (3.6, "transform:scale(1.15)"), (3.8, "transform:none"), (5.4, "transform:none"), (5.6, "transform:scale(0)")], center=True)
    face = g(look, g(sees, eyes(92, p["bg"])) + g(glad, eyes(92, p["bg"], "happy"), 'opacity="0"'))
    return (f'<clipPath id="tp"><path d="M-200 -130H200V-10H-200Z"/></clipPath><g clip-path="url(#tp)">{at(0, -62, g(up, body(92, p["ink"]) + face))}</g>'
            f'<g transform="translate(0 36)"><rect x="-105" y="-58" width="210" height="122" rx="16" fill="{p["bg"]}" stroke="{p["line"]}" stroke-width="5"/>'
            f'<path d="M-76 -32H0" stroke="{p["idle"]}" stroke-width="9" stroke-linecap="round"/><g fill="{p["idle"]}" opacity=".5">{code}</g>'
            f'<clipPath id="sc"><rect class="{fill}" x="-92" y="-20" width="184" height="80"/></clipPath><g clip-path="url(#sc)" fill="{p["a"]}">{code}</g>'
            f'<rect class="{scan}" opacity="0" x="-3" y="-22" width="6" height="76" rx="3" fill="{p["a"]}"/>' + at(103, 54, g(pop, badge(p, 27)))
            + "</g>")


def sensors(p, s):
    """Five sleepy sensor bots wake one at a time, report to the hub and nod off again."""
    T, out, bots = 6, [], []
    xs = (-172, -86, 0, 86, 172)
    out.append(shelf(p, 86))
    look = []
    for k, i in enumerate((1, 4, 2, 0, 3)):
        x, t = xs[i], k * 1.2
        on = s.kf(T, [(t, "opacity:0"), (t + .12, "opacity:1"), (t + 1.0, "opacity:1"), (t + 1.16, "opacity:0")], "linear")
        hop = s.kf(T, [(t, T_()), (t + .12, T_(0, 4, 0, 1.06, .9)), (t + .32, T_(0, -16, 0, .96, 1.05)), (t + .55, T_(0, 2, 0, 1.04, .95)), (t + .7, T_())], center=True)
        bots.append(at(x, 58, g(hop, body(58, p["bg"], p["line"]) + eyes(58, p["idle"], "shut") + g(on, body(62, p["a"]) + eyes(62, p["bg"]), 'opacity="0"'))))
        look += [(t + .1, T_(x * .07, 7)), (t + 1.1, T_(x * .07, 7))]
        path = f"M{x} 34Q{x * .75:g} -40 {x * .16:g} -50L0 -58"
        out.append(ride(f'<circle r="9" fill="{p["a"]}"/>', path, T, t - T, [(0, 0), (.3, 0), (.85, 1)]))
    hub = s.kf(1.2, [(0, T_()), (.82, T_()), (.95, T_(0, 0, 0, 1.12, 1.12)), (1.2, T_())], center=True)
    out.append(at(0, -62, g(hub, body(84, p["ink"]) + g(s.kf(T, look), eyes(84, p["bg"])))))
    return "".join(out + bots)


# ---------- page pieces ----------
def svg(W, H, sheet, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><style>{"".join(sheet.css)}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.go{{display:none}}}}</style>{inner}</svg>\n')


def pile(p, s):
    """The small bot has to prove itself: first try fails, second try passes. The big one judges, one sleeps through it. Floor is y=0."""
    T, c = 9, p["bg"]
    # the small one
    jump = [(1.2, T_()), (1.45, T_(0, 9, 0, 1.12, .78) + ";animation-timing-function:cubic-bezier(.2,.7,.4,1)"), (1.9, T_(0, -92, 180) + ";animation-timing-function:cubic-bezier(.6,0,.8,.3)"),
            (2.35, T_(0, 0, 360)), (2.45, T_(0, 9, 360, 1.14, .76)), (2.7, T_(0, 0, 360)),
            (3.9, T_(0, 0, 360)), (4.15, T_(0, 9, 360, 1.12, .78) + ";animation-timing-function:cubic-bezier(.2,.7,.4,1)"), (4.6, T_(0, -100, 180) + ";animation-timing-function:cubic-bezier(.6,0,.8,.3)"),
            (5.05, T_()), (5.15, T_(0, 9, 0, 1.14, .76)), (5.4, T_(0, -8)), (5.6, T_())]
    bad, good = s.show(T, [(1.9, 4.6)], .03), s.show(T, [(4.6, 8.5)], .03)
    pop = s.kf(T, [(5.5, "transform:scale(0)"), (5.8, "transform:scale(1.2)"), (6, "transform:none"), (8.3, "transform:none"), (8.5, "transform:scale(0)")], center=True)
    small = (body(68, p["idle"]) + eyes(68, c) + g(bad, body(69, p["b"]) + eyes(68, c, "x"), 'opacity="0"')
             + g(good, body(69, p["a"]) + eyes(68, c, "happy"), 'opacity="0"'))
    small = at(-62, -121, g(s.kf(T, jump, center=True), small) + at(34, -26, g(pop, badge(p, 16))))
    # the one it stands on
    push = [(1.2, T_()), (1.45, T_(0, 4, 0, 1.04, .92)), (1.65, T_()), (2.35, T_()), (2.48, T_(0, 5, 0, 1.06, .88)), (2.8, T_()), (3.9, T_()), (4.15, T_(0, 4, 0, 1.04, .92)), (4.35, T_()), (5.05, T_()), (5.18, T_(0, 5, 0, 1.06, .88)), (5.5, T_())]
    up = [(0, T_(0, -3)), (1.5, T_(0, -3)), (1.9, T_(0, -12)), (2.4, T_(0, 2)), (2.7, T_(-8, 0)), (3.5, T_(8, 0)), (4.2, T_(0, -3)), (4.6, T_(0, -12)), (5.1, T_(0, -3))]
    calm, glad = s.show(T, [(0, 5.2), (8.5, T)], .04), s.show(T, [(5.2, 8.5)], .04)
    base = at(-62, -44, g(s.kf(T, push, center=True), body(96, p["a"]) + g(calm, g(s.kf(T, up), eyes(96, c))) + g(glad, eyes(96, c, "happy"), 'opacity="0"')))
    # the judge
    watch = [(0, T_(-16, -2)), (1.5, T_(-16, -4)), (1.9, T_(-14, -24)), (2.4, T_(-16, -2)), (2.6, T_(-16, -2, 0, 1, .45)), (3.6, T_(-16, -2, 0, 1, .45)), (3.8, T_(-16, -4)), (4.2, T_(-16, -4)), (4.6, T_(-14, -24)), (5.1, T_(-16, -2)),
             (6.9, T_(-16, -2)), (7.1, T_(0, 0)), (7.5, T_(0, 0)), (7.58, T_(0, 0, 0, 1, .08)), (7.7, T_(0, 0)), (8.5, T_(0, 0)), (8.8, T_(-16, -2))]
    no = s.kf(T, [(2.7, T_())] + [(2.8 + .14 * i, T_(7 if i % 2 else -7)) for i in range(5)] + [(3.6, T_()), (5.6, T_()), (5.75, T_(0, 4, 0, 1.03, .95)), (6.0, T_(0, -18, 0, .98, 1.03)), (6.25, T_(0, 4, 0, 1.03, .95)), (6.45, T_())], center=True)
    judge = at(66, -62, g(no, body(134, p["ink"]) + g(s.kf(T, watch, center=True), eyes(134, c))))
    # the sleeper on top of the judge, bounced awake
    toss = s.kf(T, [(0, T_()), (1.2, T_(0, 3, 0, 1.03, .95)), (2.4, T_()), (3.6, T_(0, 3, 0, 1.03, .95)), (4.8, T_()), (5.75, T_(0, 4)), (6.1, T_(0, -42, 9)), (6.4, T_(0, 4, 0, 1.08, .86)), (6.6, T_()), (7.8, T_(0, 3, 0, 1.03, .95)), (T, T_())], center=True)
    awake = s.show(T, [(5.85, 7.6)], .05)
    sleeper = at(70, -163, g(toss, body(84, p["bg"], p["idle"], 6) + g(s.show(T, [(0, 5.8), (7.65, T)], .05), eyes(84, p["idle"], "shut")) + g(awake, eyes(84, p["idle"]), 'opacity="0"')))
    zs = ""
    for k in range(2):
        z = s.kf(T, [(t, v) for b in (.6 + k * .7, 3 + k * .7) for t, v in ((b, T_(0, 0, 0, .5, .5) + ";opacity:0"), (b + .5, T_(8, -12, 0, .8, .8) + ";opacity:1"), (b + 1.5, T_(20, -38) + ";opacity:0"))], "linear")
        zs += at(108, -204, g(z, f'<path d="M0 -14H15L0 4H15" fill="none" stroke="{p["idle"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>', 'opacity="0"'))
    return shelf(p, 0, 145) + base + small + judge + sleeper + zs


def hero(p, phone):
    s = Sheet()
    look = s.kf(7, [(0, "transform:none"), (1.6, "transform:none"), (1.9, "transform:translateX(40px)"), (3.2, "transform:translateX(40px)"), (3.5, "transform:translateX(-40px)"), (4.8, "transform:translateX(-40px)"), (5.1, "transform:none")])
    blink = s.kf(3.5, [(0, "transform:none"), (2.5, "transform:none"), (2.58, "transform:scaleY(.08)"), (2.7, "transform:none"), (2.86, "transform:none"), (2.94, "transform:scaleY(.08)"), (3.06, "transform:none")], center=True)
    if phone:
        W, H, name, art = 640, 430, (14, 92, 84), at(320, 400, pile(p, s), " scale(1.05)")
    else:
        W, H, name, art = 1280, 350, (4, 238, 124), at(1112, 318, pile(p, s), " scale(1.08)")
    out = [HEAD.draw("Rajiv Ranganath", *name, p["ink"], -.02, (look, blink)),
           art]
    return svg(W, H, s, "".join(out))


def project(p, phone, scene, name, text):
    s = Sheet()
    art = scene(p, s)
    if phone:
        W, H, x, y, fs, ts, tw, art = 640, 420, 16, 66, 48, 30, 610, at(320, 278, art, " scale(1.15)")
    else:
        W, H, x, y, fs, ts, tw, art = 1280, 264, 8, 124, 58, 31, 640, at(1040, 134, art, " scale(1.12)")
    return svg(W, H, s, HEAD.draw(name, x, y, fs, p["ink"], -.01) + BODY.para(text, x + 1, y + ts * 1.6, ts, p["mute"], tw) + art)


ROWS = (("ledger", ledger, "LedgerGuard", "Catches the payments AI matches wrongly."),
        ("handover", handover, "Cold Handover", "Can a new AI agent take over mid-project?"),
        ("orbit", orbit, "Orbit Guard", "Warns when space debris gets too close."),
        ("recall", recall, "RecallRelay", "Handles product recalls from a photo."),
        ("sensors", sensors, "Sensor Scheduling", "Sensors that learn when to wake up."))

if __name__ == "__main__":
    for theme, p in THEMES.items():
        for phone in (False, True):
            files = {"hero": hero(p, phone), **{k: project(p, phone, f, a, b) for k, f, a, b in ROWS}}
            for key, data in files.items():
                with open(os.path.join(OUT, f"{key}-{'phone-' if phone else ''}{theme}.svg"), "w") as f:
                    f.write(data)
