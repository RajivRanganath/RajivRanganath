"""Animated SVG posters for the profile README.

All text is turned into vector outlines, so the posters look the same on every OS, and all motion is CSS
inside the SVG, so it plays in GitHub's <img> tags. Every number comes from the linked repo READMEs.
Build (macOS, needs the system fonts):  pip install fonttools uharfbuzz && python3 assets/src/motion.py
"""
import os
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SYS = "/System/Library/Fonts/"
HOLD, FADE = 4.5, 0.4  # seconds the finished poster stays up; fade at loop end
EASE = "cubic-bezier(.33,1,.68,1)"  # ease-out cubic
EXPO = "cubic-bezier(.16,1,.3,1)"  # ease-out expo, for type and digits
SPRING = "cubic-bezier(.34,1.56,.64,1)"  # overshoots ~10%, for units popping in
THEMES = {"light": dict(bg="#f1f2f4", ink="#0e1116", mute="#5b6270", line="#cfd3da", acc="#ff4f1a"),
          "dark": dict(bg="#0d1014", ink="#eceef1", mute="#8a919c", line="#2a3038", acc="#ff5a26")}


class Font:
    def __init__(self, key, file, index, tracking=0.0):
        self.key, self.tracking = key, tracking
        self.tt = TTFont(SYS + file, fontNumber=index)
        self.glyphs = self.tt.getGlyphSet()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(SYS + file), index))
        self.upem = self.tt["head"].unitsPerEm
        self.asc, self.desc, self.gap = self.tt["hhea"].ascent, -self.tt["hhea"].descent, self.tt["hhea"].lineGap

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance + self.tracking * self.upem
        return out, x

    def width(self, text, size):
        return self.shape(text)[1] * size / self.upem


F = {"d": Font("d", "Avenir Next Condensed.ttc", 8, -0.01),  # display: Heavy, letter-spacing -.01em
     "b": Font("b", "HelveticaNeue.ttc", 0), "bm": Font("bm", "HelveticaNeue.ttc", 10),
     "m": Font("m", "Menlo.ttc", 0), "mb": Font("mb", "Menlo.ttc", 1)}


class Scene:
    def __init__(self, h, dur, p):
        self.h, self.p, self.T = h, p, dur + HOLD
        self.defs, self.body, self.css, self.clips, self.n = {}, [], [], [], 0

    # ---- text ----
    def run(self, fk, text, x, y, size, fill, anchor="start"):
        f = F[fk]
        glyphs, w = f.shape(text)
        s = size / f.upem
        x -= {"start": 0, "middle": w * s / 2, "end": w * s}[anchor]
        uses = [f'<use href="#{r}" x="{gx:.0f}"/>' for gid, gx in glyphs if (r := self.glyph(fk, gid))]
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})" fill="{fill}">{"".join(uses)}</g>'

    @staticmethod
    def baseline(fk, top, size, lh=None):
        """CSS line box: baseline = top + half-leading + ascent (line-height normal when lh is None)."""
        f = F[fk]
        a, d = f.asc * size / f.upem, f.desc * size / f.upem
        box = lh * size if lh else a + d + f.gap * size / f.upem
        return top + (box - a - d) / 2 + a

    def block(self, fk, lines, x, top, size, lh, fill):
        """lines: list of strings or lists of (text, color) segments."""
        out = []
        for i, line in enumerate(lines):
            y = self.baseline(fk, top, size, lh) + i * (lh or 1) * size
            cx = x
            for text, color in ([(line, fill)] if isinstance(line, str) else line):
                out.append(self.run(fk, text, cx, y, size, color))
                cx += F[fk].width(text, size)
        return "".join(out)

    @staticmethod
    def wrap(fk, text, size, width):
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and F[fk].width(trial, size) > width:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + [cur]

    # ---- motion ----
    def anim(self, frames, timing=EASE, extra=""):
        """frames: [(seconds, 'css decls')]. Returns a class name; holds first/last frame outside the range."""
        self.n += 1
        name = f"a{self.n}"
        pct = lambda t: f"{max(0, min(100, t / self.T * 100)):.3f}%"
        kf = [f"0%{{{frames[0][1]}}}"] + [f"{pct(t)}{{{d}}}" for t, d in frames] + [f"100%{{{frames[-1][1]}}}"]
        self.css.append(f".{name}{{animation:{name} {self.T:.2f}s {timing} infinite both;{extra}}}"
                        f"@keyframes {name}{{{''.join(kf)}}}")
        return name

    def reveal(self, inner, delay, dur=0.5, dy=14):
        c = self.anim([(delay, f"opacity:0;transform:translateY({dy}px)"), (delay + dur, "opacity:1;transform:none")])
        return f'<g class="{c}">{inner}</g>'

    def states(self, items):
        """Discrete swaps (counters, labels). items: [(start_time, svg)]; the last one is the resting state."""
        out = []
        for i, (t0, svg) in enumerate(items):
            t1 = items[i + 1][0] if i + 1 < len(items) else None
            frames = [(0, "opacity:0"), (t0, "opacity:1")] + ([(t1, "opacity:0")] if t1 is not None else [])
            if t0 <= 0:
                frames = frames[1:]
                frames[0] = (0, "opacity:1")
            c = self.anim(frames, "steps(1,end)")
            out.append(f'<g class="{c}" opacity="{1 if t1 is None else 0}">{svg}</g>')
        return "".join(out)

    def unit(self, shape, colors, pop=True, shimmer=None):
        """A square or dot whose fill steps through colors: [(time, fill, stroke)]; first is the start state.
        The first change springs in from nothing with a little overshoot; shimmer=time dims it briefly during the hold."""
        decl = lambda f, s, sc="none": f"fill:{f};stroke:{s};transform:{sc}"
        frames = [(0, decl(*colors[0][1:]))]
        for i, (t, fill, stroke) in enumerate(colors[1:]):
            prev = frames[-1][1]
            if pop and i == 0:
                frames += [(t - .001, prev), (t, decl(fill, stroke, "scale(0)") + f";animation-timing-function:{SPRING}"),
                           (t + .45, decl(fill, stroke))]
            else:
                frames += [(t, prev), (t + .18, decl(fill, stroke))]
        c = self.anim(frames, "ease-out", "transform-box:fill-box;transform-origin:center")
        last = colors[-1]
        out = shape.replace("/>", f' class="{c}" fill="{last[1]}" stroke="{last[2]}"/>')
        if shimmer:
            sh = self.anim([(shimmer, "opacity:1"), (shimmer + .16, "opacity:.35"), (shimmer + .7, "opacity:1")], "ease-in-out")
            out = f'<g class="{sh}">{out}</g>'
        return out

    def clip(self, x, y, w, h):
        self.n += 1
        self.clips.append(f'<clipPath id="c{self.n}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/></clipPath>')
        return f"c{self.n}"

    def kinetic(self, fk, text, x, y, size, fill, delay, stagger=.035):
        """Display type: each letter rises into place from behind the baseline, one after another."""
        f = F[fk]
        glyphs, _ = f.shape(text)
        s = size / f.upem
        cid = self.clip(0, y - 1.05 * size, 1280, 1.3 * size)
        out = []
        for i, (gid, gx) in enumerate(glyphs):
            ref = self.glyph(fk, gid)
            if not ref:
                continue
            t = delay + i * stagger
            c = self.anim([(t, f"transform:translateY({1.3 * size:.0f}px)"), (t + .75, "transform:none")], EXPO)
            out.append(f'<g class="{c}"><use href="#{ref}" transform="translate({x + gx * s:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})" fill="{fill}"/></g>')
        return f'<g clip-path="url(#{cid})">{"".join(out)}</g>'

    def words(self, fk, lines, x, top, size, lh, fill, delay, stagger=.028):
        """Body text: words fade up one by one, reading order."""
        out, k = [], 0
        sp = F[fk].width(" ", size)
        for i, line in enumerate(lines):
            y = self.baseline(fk, top, size, lh) + i * lh * size
            cx = x
            for word in line.split(" "):
                t = delay + k * stagger
                c = self.anim([(t, f"opacity:0;transform:translateY({size * .5:.0f}px)"), (t + .5, "opacity:1;transform:none")])
                out.append(f'<g class="{c}">{self.run(fk, word, cx, y, size, fill)}</g>')
                cx += F[fk].width(word, size) + sp
                k += 1
        return "".join(out)

    def lines(self, fk, lines, x, top, size, lh, fill, delay, stagger=.08):
        """Captions: each line slides in from the left in turn."""
        out = []
        for i, line in enumerate(lines):
            c = self.anim([(delay + i * stagger, "opacity:0;transform:translateX(-12px)"), (delay + i * stagger + .5, "opacity:1;transform:none")])
            out.append(f'<g class="{c}">{self.block(fk, [line], x, top + i * lh * size, size, lh, fill)}</g>')
        return "".join(out)

    def odometer(self, values, x, y, size, fill, suffix=""):
        """Big number whose digits roll like an odometer. values: [(time, int)], first at time 0, last is the resting value."""
        f = F["d"]
        dw = max(f.width(str(d), size) for d in range(10))
        pitch = size
        top = max(v for _, v in values)
        out = []

        def strip(col_x, rows, pos_of):
            parts = [self.run("d", ch, col_x + (dw - f.width(ch, size)) / 2, y + k * pitch, size, fill) for k, ch in enumerate(rows) if ch]
            frames, prev = [], None
            for i, (t, v) in enumerate(values):
                cur = f"transform:translateY({-pos_of(v) * pitch:.0f}px)"
                if prev is None:
                    frames.append((0, cur))
                elif cur != prev:
                    gap = (values[i + 1][0] - t) if i + 1 < len(values) else .3
                    frames += [(t, prev), (t + min(.28, gap * .9), cur)]
                prev = cur
            c = self.anim(frames, EXPO)
            return f'<g class="{c}" style="{prev}">{"".join(parts)}</g>'

        cid = self.clip(x - 20, y - .82 * size, 2 * dw + 40, .95 * size)
        cols = strip(x, [""] + [str(k) for k in range(1, top // 10 + 1)], lambda v: v // 10)
        cols += strip(x + dw, [str(k % 10) for k in range(top + 1)], lambda v: v)
        out.append(f'<g clip-path="url(#{cid})">{cols}</g>')
        if suffix:
            out.append(self.run("d", suffix, x + 2 * dw, y, size, fill))
        # no tens digit: slide the whole number left so it stays flush with the column
        frames, prev = [], None
        for t, v in values:
            cur = f"transform:translateX({-dw if v < 10 else 0:.0f}px)"
            if prev is None:
                frames.append((0, cur))
            elif cur != prev:
                frames += [(t, prev), (t + .3, cur)]
            prev = cur
        c = self.anim(frames, EXPO)
        return f'<g class="{c}" style="{prev}">{"".join(out)}</g>'

    def glyph(self, fk, gid):
        ref = f"{fk}{gid}"
        if ref not in self.defs:
            f = F[fk]
            pen = SVGPathPen(f.glyphs)
            f.glyphs[f.tt.getGlyphName(gid)].draw(pen)
            self.defs[ref] = pen.getCommands()
        return ref if self.defs[ref] else None

    def svg(self):
        p = self.p
        scene = self.anim([(0, "opacity:0"), (0.3, "opacity:1"), (self.T - FADE, "opacity:1"), (self.T, "opacity:0")], "linear")
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items() if d)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="{self.h}" viewBox="0 0 1280 {self.h}">'
                f'<style>{"".join(self.css)}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
                f'<defs>{defs}{"".join(self.clips)}</defs><rect width="100%" height="100%" fill="{p["bg"]}"/>'
                f'<g class="{scene}">{"".join(self.body)}</g></svg>\n')


def text_block(s, name, line, num, cap, counts=None, suffix=""):
    p = s.p
    s.body.append(s.kinetic("d", name, 56, s.baseline("d", 50, 76, .86), 76, p["ink"], 0))
    s.body.append(s.words("b", s.wrap("b", line, 21, 500), 58, 128, 21, 1.38, p["mute"], .25))
    y = s.baseline("d", 240, 128, .86)
    big = s.odometer(counts, 54, y, 128, p["acc"], suffix) if counts else s.kinetic("d", num, 54, y, 128, p["acc"], .4, .06)
    s.body.append(s.reveal(big, .3, .5, 0) if counts else big)
    s.body.append(s.lines("m", cap, 58, 360, 17, 1.5, p["mute"], .55))


def rect(x, y, w, h):
    return f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" stroke-width="2"/>'


def hero(p):
    s = Scene(640, 4.2, p)
    s.body.append(s.kinetic("d", "RAJIV", 52, s.baseline("d", 78, 122, .86), 122, p["ink"], 0, .05))
    s.body.append(s.kinetic("d", "RANGANATH", 52, s.baseline("d", 184, 122, .86), 122, p["ink"], .2, .05))
    s.body.append(s.words("bm", s.wrap("bm", "I build AI systems and make them prove their answers.", 30, 560), 58, 340, 30, 1.25, p["ink"], .6, .04))
    who = ["SDE intern at IDEN Systems", "Final-year CS, Bengaluru, graduating May 2027", "Open to SDE, forward-deployed and AI roles"]
    s.body.append(s.lines("m", who, 58, 448, 17, 1.7, p["mute"], 1.0))
    P = [(4, -44.9), (8, -4.2), (16, 10.3), (32, 47.1, 37.3, 56.8), (64, 114.4, 92.7, 136.0)]
    X = lambda n: 760 + ({4: 0, 8: 1, 16: 2, 32: 3, 64: 4}[n]) * 112
    Y = lambda v: 418 - v * 2.25
    t_at = lambda k: .8 + 2.2 * (1 - (1 - max(0, min(1, k))) ** (1 / 3))  # inverse of the line's ease-out draw
    fade = lambda k0, k1: s.anim([(t_at(k0), "opacity:0"), (t_at(k1), "opacity:1")], "linear")
    c = s.anim([(.6, "opacity:0"), (1.1, "opacity:1")])
    s.body.append(f'<g class="{c}">{s.run("m", "Learned QMIX minus a fixed rule, reward per day", 724, 78, 16, p["mute"])}</g>')
    s.body.append(f'<line x1="724" y1="{Y(0)}" x2="1240" y2="{Y(0)}" stroke="{p["mute"]}" stroke-width="1.5" stroke-dasharray="4 6"/>')
    s.body.append(s.run("m", "fixed rule", 1240, Y(0) + 26, 13, p["mute"], "end"))
    s.body += [s.run("m", str(q[0]), X(q[0]), 582, 14, p["mute"], "middle") for q in P]
    s.body.append(s.run("m", "sensors in the network", 724, 612, 13, p["mute"]))
    seg = [i / (len(P) - 1) for i in range(len(P))]
    for i, q in enumerate(P):
        if len(q) > 2:
            s.body.append(f'<line class="{fade(seg[i] - 1 / 12, seg[i])}" x1="{X(q[0])}" x2="{X(q[0])}" y1="{Y(q[2])}" y2="{Y(q[3])}" stroke="{p["acc"]}" stroke-width="10" stroke-opacity=".25"/>')
    pts = " ".join(f"{X(q[0])},{Y(q[1])}" for q in P)
    c = s.anim([(.8, "stroke-dashoffset:1"), (3.0, "stroke-dashoffset:0")])
    s.body.append(f'<polyline class="{c}" points="{pts}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{p["ink"]}" stroke-width="3" stroke-linejoin="round"/>')
    for i, q in enumerate(P):
        v, pos = q[1], q[1] > 0
        lab = s.run("mb", f"{'+' if pos else ''}{v}", X(q[0]) + (-16 if pos else 16), Y(v) + (-16 if pos else 30),
                    22 if v > 40 else 15, p["acc"] if pos else p["mute"], "end" if pos else "start")
        dot = f'<circle cx="{X(q[0])}" cy="{Y(v)}" r="{9 if pos else 7}" fill="{p["acc"] if pos else p["bg"]}" stroke="{p["acc"] if pos else p["ink"]}" stroke-width="3"/>'
        t0 = t_at(seg[i] - 1 / 24)
        pop = s.anim([(t0 - .001, "opacity:0;transform:scale(0)"), (t0, f"opacity:1;transform:scale(0);animation-timing-function:{SPRING}"),
                      (t0 + .5, "opacity:1;transform:none")], EASE, "transform-box:fill-box;transform-origin:center")
        s.body.append(f'<g class="{pop}">{dot}</g><g class="{fade(seg[i] - 1 / 24, seg[i] + 1 / 24)}">{lab}</g>')
    # the +114.4 point keeps breathing while the poster holds
    for t in (3.3, 4.9, 6.5):
        c = s.anim([(t - .001, "opacity:0;transform:scale(1)"), (t, "opacity:.7;transform:scale(1)"), (t + 1.4, "opacity:0;transform:scale(4)")],
                   EASE, "transform-box:fill-box;transform-origin:center")
        s.body.append(f'<circle class="{c}" cx="{X(64)}" cy="{Y(114.4)}" r="9" fill="none" stroke="{p["acc"]}" stroke-width="2" opacity="0"/>')
    s.body.append(f'<g class="{fade(.76, .86)}">{s.run("m", "ahead on all 30 test days", 1086, Y(47.1) + 34, 12, p["mute"])}</g>')
    return s


def ledger(p):
    s = Scene(470, 5.6, p)
    bad = [i % 6 != 5 for i in range(30)]
    fills = sorted(.6 + i * .06 for i in range(30) if bad[i])
    counts = [(0, 0)] + [(t, n + 1) for n, t in enumerate(fills)]
    counts += [(3.0 + (25 - v) / 25 * .9 - .018, v) for v in range(24, 0, -1)] + [(3.9, 0)]
    text_block(s, "LedgerGuard", "AI suggests which payment explains a mismatch. A checker has to prove it before the case closes.",
               "0", ["wrong cases closed out of 30 tries", "(without the checker: 25)"], counts)
    y = s.baseline("m", 70, 17)
    s.body.append(s.states([(0, s.run("m", "WITHOUT THE CHECKER: 25 wrong cases closed", 640, y, 17, p["mute"])),
                            (3.0, s.run("m", "WITH THE CHECKER: 0 closed", 640, y, 17, p["ink"]))]))
    for i in range(30):
        x, y = 640 + (i % 10) * 60, 120 + (i // 10) * 60
        hollow = (0, p["bg"], p["line"])
        seq = [hollow, (.6 + i * .06, p["acc"], p["acc"]), (3.0 + i * .025, p["line"], p["line"])] if bad[i] else [hollow, (3.0, p["line"], p["line"])]
        s.body.append(s.unit(rect(x, y, 50, 50), seq, pop=bad[i], shimmer=4.8 + (i % 10 + i // 10) * .05))
    s.body.append(s.block("m", ["each square is one AI try at closing a case where", "the refund belonged to a different customer",
                                "(synthetic test data, 5 AI models x 6 cases)"], 640, 330, 16, 1.6, p["mute"]))
    return s


def handover(p):
    s = Scene(470, 4.4, p)
    times = [.7 + i * .11 for i in range(20)]
    text_block(s, "Cold Handover", "Can a fresh AI agent take over my project from only the code and docs, with nobody to ask?", "20/20",
               ["tries where a brand-new AI agent finished", "the task and passed my hidden tests"],
               [(0, 0)] + [(t, n + 1) for n, t in enumerate(times)], "/20")
    tasks = ["T1 reproduce the benchmark", "T2 fix a specified bug", "T3 add a held-out feature", "T4 fix a bug from a vague report"]
    for r, name in enumerate(tasks):
        s.body.append(s.run("m", name, 640, s.baseline("m", 88 + r * 76, 15), 15, p["mute"]))
        for c in range(5):
            s.body.append(s.unit(rect(640 + c * 62, 110 + r * 76, 52, 40), [(0, p["bg"], p["line"]), (times[r * 5 + c], p["acc"], p["acc"])], shimmer=3.6 + (r + c) * .06))
    s.body.append(s.block("m", ["5 fresh attempts per task", "no memory, no web, no help", "67 original tests kept passing"], 960, 112, 16, 1.6, p["mute"]))
    return s


def orbit(p):
    s = Scene(470, 4.4, p)
    text_block(s, "Orbit Guard", "Tracks space debris from noisy radar data and warns before two objects get too close.", "+6.7",
               ["points more radar returns linked to a track than", "the standard method (GNN) in heavy clutter.", "Half were fake blips, so not yet a clear win."])
    for i in range(95):
        cx, cy = 640 + (i % 19) * 32 + 11, 110 + (i // 19) * 32 + 11
        col = p["mute"] if i == 61 else p["acc"]
        s.body.append(s.unit(f'<circle cx="{cx}" cy="{cy}" r="10" stroke-width="2"/>', [(0, p["bg"], p["line"]), (.6 + i * .022, col, col)], shimmer=3.4 + (i % 19 + i // 19) * .03))
    s.body.append(s.block("m", ["each dot is one seeded run: 8 objects plus", "15 fake blips per frame",
                                [("orange", p["acc"]), (": JPDA linked more returns (94 of 95)", p["mute"])]], 640, 290, 16, 1.6, p["mute"]))
    return s


def recall(p):
    s = Scene(470, 4.2, p)
    text_block(s, "RecallRelay", "Customers photo a recalled product label. AI reads the code, rules decide, a person approves.", "0",
               ["refunds approved for products outside the recall,", "across 12 label photos it had never seen"])
    for i in range(12):
        s.body.append(s.unit(rect(640 + (i % 6) * 88, 110 + (i // 6) * 88, 76, 76), [(0, p["bg"], p["line"]), (.6 + i * .12, p["acc"], p["acc"])], shimmer=2.8 + (i % 6 + i // 6) * .07))
    s.body.append(s.block("m", ["each square is one new photo. It misread 2 of 22", "product codes, but neither led to a wrong refund"], 640, 300, 16, 1.6, p["mute"]))
    return s


if __name__ == "__main__":
    for name, build in (("hero", hero), ("ledger", ledger), ("handover", handover), ("orbit", orbit), ("recall", recall)):
        for theme, p in THEMES.items():
            path = os.path.join(OUT, f"{name}-{theme}.svg")
            with open(path, "w") as f:
                f.write(build(p).svg())
            print(path, os.path.getsize(path) // 1024, "KB")
