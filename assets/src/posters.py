"""SVG rows for the profile README: one hero and one row per project.

Text is turned into vector outlines so it looks the same on every OS. Backgrounds are transparent so the
rows sit directly on GitHub's page. Marks fade in once on load, then stay still.
Every number comes from the linked repo READMEs.
Build (macOS, needs the system fonts):  pip install fonttools uharfbuzz && python3 assets/src/posters.py
"""
import os
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SYS = "/System/Library/Fonts/"
W, RX, RW = 1280, 720, 560  # page width, right column start and width
THEMES = {"light": dict(ink="#1f2328", mute="#59636e", line="#d1d9e0", acc="#c2741c"),
          "dark": dict(ink="#e6edf3", mute="#9198a1", line="#30363d", acc="#e0ae6c")}


class Font:
    def __init__(self, file, index):
        self.tt = TTFont(SYS + file, fontNumber=index)
        self.glyphs = self.tt.getGlyphSet()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(SYS + file), index))
        self.upem = self.tt["head"].unitsPerEm

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance
        return out, x

    def width(self, text, size):
        return self.shape(text)[1] * size / self.upem


F = {"d": Font("Avenir Next Condensed.ttc", 8), "b": Font("HelveticaNeue.ttc", 0), "bm": Font("HelveticaNeue.ttc", 10)}


class Row:
    def __init__(self, h, p):
        self.h, self.p, self.defs, self.body, self.marks = h, p, {}, [], 0

    def text(self, fk, text, x, y, size, color, anchor="start"):
        f = F[fk]
        glyphs, w = f.shape(text)
        s = size / f.upem
        x -= {"start": 0, "middle": w * s / 2, "end": w * s}[anchor]
        uses = []
        for gid, gx in glyphs:
            ref = f"{fk}{gid}"
            if ref not in self.defs:
                pen = SVGPathPen(f.glyphs)
                f.glyphs[f.tt.getGlyphName(gid)].draw(pen)
                self.defs[ref] = pen.getCommands()
            if self.defs[ref]:
                uses.append(f'<use href="#{ref}" x="{gx:.0f}"/>')
        self.body.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.5f} {-s:.5f})" fill="{self.p[color]}">{"".join(uses)}</g>')

    def para(self, fk, text, x, y, size, color, width, lh=1.4):
        cur, lines = "", []
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and F[fk].width(trial, size) > width:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        for i, line in enumerate(lines + [cur]):
            self.text(fk, line, x, y + i * lh * size, size, color)

    def mark(self, x, y, w, h, on, r=3):
        """One run: filled in the accent color, or an outline."""
        delay = self.marks * .012
        self.marks += 1
        paint = f'fill="{self.p["acc"]}"' if on else f'fill="none" stroke="{self.p["mute"]}" stroke-width="1.5" stroke-opacity=".6"'
        self.body.append(f'<rect class="m" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" {paint}/>')

    def svg(self):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items() if d)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}">'
                "<style>.m{animation:m .5s ease-out both}@keyframes m{from{opacity:0}}"
                "@media (prefers-reduced-motion:reduce){.m{animation:none}}</style>"
                f'<defs>{defs}</defs>{"".join(self.body)}</svg>\n')


def hero(p):
    s = Row(250, p)
    s.text("d", "Rajiv Ranganath", 0, 104, 124, "ink")
    s.text("bm", "I build AI systems and make them prove their answers.", 2, 170, 34, "ink")
    s.text("b", "SDE intern at IDEN Systems. Final-year CS in Bengaluru, graduating May 2027.", 2, 218, 26, "mute")
    return s


def project(p, name, line, caption):
    s = Row(236, p)
    s.body.append(f'<line x1="0" x2="{W}" y1="1" y2="1" stroke="{p["line"]}" stroke-width="2"/>')
    s.text("d", name, 0, 84, 58, "ink")
    s.para("b", line, 2, 132, 26, "mute", 610)
    s.para("b", caption, RX, 170, 24, "mute", RW)
    return s


def marl(p):
    s = project(p, "Sensor Scheduling", "Energy-harvesting sensors learn together when to wake up and report. Final-year research, simulated.", "Reward against the default rule, 4 to 64 sensors. A rule tuned per size ties it at 32 and beats it at 64.")
    vals, base, k = (-44.9, -4.2, 10.3, 47.1, 114.4), 96, .52
    for i, v in enumerate(vals):
        x, h = RX + i * 116, max(abs(v) * k, 3)
        s.mark(x, base - h if v > 0 else base, 96, h, v > 0, 2)
        s.text("bm", f"{v:+.1f}", x + 48, base - h - 8 if v > 0 else base - 10, 22, "ink" if v > 0 else "mute", "middle")
    s.body.append(f'<line x1="{RX}" x2="{W}" y1="{base}" y2="{base}" stroke="{p["mute"]}" stroke-width="1.5"/>')
    return s


def ledger(p):
    s = project(p, "LedgerGuard", "AI suggests which payment explains a mismatch. A checker has to prove it before the case closes.",
                "Wrong cases closed out of 30 tries, on synthetic test data.")
    for r, (label, n) in enumerate((("Without the checker: 25", 25), ("With it: 0", 0))):
        y = 48 + r * 54
        s.text("bm", label, RX, y, 22, "ink")
        for i in range(30):
            s.mark(RX + i * 18.8, y + 12, 14, 14, i < n, 2)
    return s


def handover(p):
    s = project(p, "Cold Handover", "Can a fresh AI agent take over my project from only the code and docs?",
                "20 of 20 fresh attempts finished the task and passed my hidden tests.")
    for i in range(20):
        s.mark(RX + i % 10 * 46, 48 + i // 10 * 46, 36, 36, True)
    return s


def orbit(p):
    s = project(p, "Orbit Guard", "Tracks space debris from noisy radar and warns before two objects get too close.",
                "Beat the standard method at linking radar returns in 94 of 95 runs, but half were fake blips.")
    for i in range(95):
        s.mark(RX + i % 19 * 29.8, 30 + i // 19 * 21, 14, 14, i != 61, 7)
    return s


def recall(p):
    s = project(p, "RecallRelay", "Customers photo a recalled product label. AI reads the code, rules decide, a person approves.",
                "12 unseen label photos, 0 refunds approved for products outside the recall.")
    for i in range(12):
        s.mark(RX + i % 6 * 46, 48 + i // 6 * 46, 36, 36, True)
    return s


if __name__ == "__main__":
    for build in (hero, marl, ledger, handover, orbit, recall):
        for theme, p in THEMES.items():
            with open(os.path.join(OUT, f"{build.__name__}-{theme}.svg"), "w") as f:
                f.write(build(p).svg())
