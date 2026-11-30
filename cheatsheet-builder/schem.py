"""Tiny schematic toolkit for reportlab canvases. All coordinates in mm."""
import math
import re
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth


def rich_segments(s):
    segs, buf, i = [], "", 0
    while i < len(s):
        ch = s[i]
        if ch == "_" and i + 1 < len(s):
            if buf:
                segs.append((buf, False))
                buf = ""
            if s[i + 1] == "{":
                j = s.index("}", i)
                segs.append((s[i + 2:j], True))
                i = j + 1
            else:
                m = re.match(r"[A-Za-z0-9,+−]+", s[i + 1:])
                segs.append((m.group(0), True))
                i += 1 + len(m.group(0))
            continue
        buf += ch
        i += 1
    if buf:
        segs.append((buf, False))
    return segs


class S:
    def __init__(self, c, fs, lw=0.55):
        self.c, self.fs = c, fs
        c.setLineWidth(lw)
        c.setStrokeColor(colors.black)
        c.setFillColor(colors.black)
        c.setDash()

    # ---------- basics ----------
    def wire(self, *pts, dash=False):
        c = self.c
        if dash:
            c.setDash(1.2, 1.0)
        p = c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for x, y in pts[1:]:
            p.lineTo(x * mm, y * mm)
        c.drawPath(p, stroke=1, fill=0)
        if dash:
            c.setDash()

    def dot(self, x, y, r=0.38):
        self.c.circle(x * mm, y * mm, r * mm, stroke=0, fill=1)

    def term(self, x, y, r=0.5):
        self.c.setFillColor(colors.white)
        self.c.circle(x * mm, y * mm, r * mm, stroke=1, fill=1)
        self.c.setFillColor(colors.black)

    def ground(self, x, y, lead=0.9):
        self.wire((x, y), (x, y - lead))
        y -= lead
        for w, dy in [(2.4, 0), (1.6, 0.5), (0.8, 1.0)]:
            self.wire((x - w / 2, y - dy), (x + w / 2, y - dy))

    def arrow(self, a, b, head=0.9, color=None):
        c = self.c
        if color:
            c.setStrokeColor(color)
            c.setFillColor(color)
        self.wire(a, b)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        hx, hy = b
        p = c.beginPath()
        p.moveTo(hx * mm, hy * mm)
        for s in (2.6, -2.6):
            p.lineTo((hx - head * math.cos(ang + s / 6)) * mm, (hy - head * math.sin(ang + s / 6)) * mm)
        p.close()
        c.drawPath(p, stroke=1, fill=1)
        c.setStrokeColor(colors.black)
        c.setFillColor(colors.black)

    def text(self, x, y, s, anchor="l", bold=False, size=None, color=None, italic=False):
        c = self.c
        size = size or self.fs
        font = "CB" if bold else ("CI" if italic else "C")
        segs = rich_segments(s)
        w = sum(stringWidth(t, font, size * (0.7 if sub else 1)) for t, sub in segs)
        X = x * mm - (w / 2 if anchor == "c" else (w if anchor == "r" else 0))
        Y = y * mm - size * 0.33
        if color:
            c.setFillColor(color)
        for t, sub in segs:
            sz = size * (0.7 if sub else 1)
            c.setFont(font, sz)
            c.drawString(X, Y - (size * 0.22 if sub else 0), t)
            X += stringWidth(t, font, sz)
        c.setFillColor(colors.black)
        return w / mm

    # ---------- two-terminal parts ----------
    def _two(self, a, b, bl, body):
        (x1, y1), (x2, y2) = a, b
        L = math.hypot(x2 - x1, y2 - y1)
        dx, dy = (x2 - x1) / L, (y2 - y1) / L
        st = (L - bl) / 2
        self.wire(a, (x1 + dx * st, y1 + dy * st))
        self.wire((x2 - dx * st, y2 - dy * st), b)
        c = self.c
        c.saveState()
        c.translate((x1 + dx * st) * mm, (y1 + dy * st) * mm)
        c.rotate(math.degrees(math.atan2(dy, dx)))
        body(c)
        c.restoreState()

    def res(self, a, b, bl=4.4):
        def body(c):
            n = 6
            p = c.beginPath()
            p.moveTo(0, 0)
            for i in range(n):
                p.lineTo((i + 0.5) * bl / n * mm, (0.75 if i % 2 == 0 else -0.75) * mm)
            p.lineTo(bl * mm, 0)
            c.drawPath(p, stroke=1, fill=0)
        self._two(a, b, bl, body)

    def cap(self, a, b):
        def body(c):
            c.line(0, 0, 0.4 * mm, 0)
            c.line(0.4 * mm, -1.4 * mm, 0.4 * mm, 1.4 * mm)
            c.line(0.9 * mm, -1.4 * mm, 0.9 * mm, 1.4 * mm)
            c.line(0.9 * mm, 0, 1.3 * mm, 0)
        self._two(a, b, 1.3, body)

    def ind(self, a, b, bl=4.8):
        def body(c):
            n = 4
            w = bl / n
            for i in range(n):
                c.arc(i * w * mm, -w / 2 * mm, (i + 1) * w * mm, w / 2 * mm, 0, 180)
        self._two(a, b, bl, body)

    def vsrc(self, a, b, ac=False):
        """Voltage source, + at b."""
        def body(c):
            c.setFillColor(colors.white)
            c.circle(1.8 * mm, 0, 1.8 * mm, stroke=1, fill=1)
            c.setFillColor(colors.black)
            if ac:
                p = c.beginPath()
                p.moveTo(1.8 * mm, -1.1 * mm)
                for k in range(21):
                    t = k / 20
                    p.lineTo((1.8 + 0.9 * math.sin(2 * math.pi * t)) * mm, (-1.1 + 2.2 * t) * mm)
                c.drawPath(p, stroke=1, fill=0)
            else:
                c.line(2.7 * mm, -0.45 * mm, 2.7 * mm, 0.45 * mm)
                c.line(2.25 * mm, 0, 3.15 * mm, 0)
                c.line(0.9 * mm, -0.45 * mm, 0.9 * mm, 0.45 * mm)
        self._two(a, b, 3.6, body)

    def isrc(self, a, b):
        """Current source, arrow a -> b."""
        def body(c):
            c.setFillColor(colors.white)
            c.circle(1.8 * mm, 0, 1.8 * mm, stroke=1, fill=1)
            c.setFillColor(colors.black)
            c.line(0.7 * mm, 0, 2.5 * mm, 0)
            p = c.beginPath()
            p.moveTo(2.9 * mm, 0)
            p.lineTo(2.2 * mm, 0.5 * mm)
            p.lineTo(2.2 * mm, -0.5 * mm)
            p.close()
            c.drawPath(p, stroke=1, fill=1)
        self._two(a, b, 3.6, body)

    def diode(self, a, b, kind="d"):
        """Anode a, cathode b. kind: d, z (zener), led."""
        def body(c):
            c.line(0, 0, 0.4 * mm, 0)
            p = c.beginPath()
            p.moveTo(0.4 * mm, 1.0 * mm)
            p.lineTo(0.4 * mm, -1.0 * mm)
            p.lineTo(2.0 * mm, 0)
            p.close()
            c.drawPath(p, stroke=1, fill=1)
            c.line(2.0 * mm, -1.0 * mm, 2.0 * mm, 1.0 * mm)
            if kind == "z":
                c.line(2.0 * mm, 1.0 * mm, 1.6 * mm, 1.35 * mm)
                c.line(2.0 * mm, -1.0 * mm, 2.4 * mm, -1.35 * mm)
            c.line(2.0 * mm, 0, 2.4 * mm, 0)
            if kind == "led":
                for off in (0.6, 1.4):
                    x0, y0 = off * mm, 1.3 * mm
                    x1, y1 = (off + 0.9) * mm, 2.2 * mm
                    c.line(x0, y0, x1, y1)
                    c.line(x1, y1, x1 - 0.45 * mm, y1)
                    c.line(x1, y1, x1, y1 - 0.45 * mm)
        self._two(a, b, 2.4, body)

    # ---------- active parts ----------
    def opamp(self, x, y, w=7.0, h=7.0, minus_top=True, signs=True):
        c = self.c
        p = c.beginPath()
        p.moveTo(x * mm, (y + h / 2) * mm)
        p.lineTo(x * mm, (y - h / 2) * mm)
        p.lineTo((x + w) * mm, y * mm)
        p.close()
        c.setFillColor(colors.white)
        c.drawPath(p, stroke=1, fill=1)
        c.setFillColor(colors.black)
        top, bot = (x, y + h / 4), (x, y - h / 4)
        if signs:
            for (px, py), sgn in [(top, "-" if minus_top else "+"), (bot, "+" if minus_top else "-")]:
                cx = px + 1.0
                self.wire((cx - 0.45, py), (cx + 0.45, py))
                if sgn == "+":
                    self.wire((cx, py - 0.45), (cx, py + 0.45))
        return {"top": top, "bot": bot, "out": (x + w, y),
                "inm": top if minus_top else bot, "inp": bot if minus_top else top}

    def npn(self, x, y):
        """Base lead starts at (x, y). Returns B, C, E points."""
        self.wire((x, y), (x + 2.0, y))
        self.c.setLineWidth(1.0)
        self.wire((x + 2.0, y - 1.7), (x + 2.0, y + 1.7))
        self.c.setLineWidth(0.55)
        self.wire((x + 2.0, y + 0.7), (x + 4.0, y + 2.2), (x + 4.0, y + 3.5))
        self.wire((x + 2.0, y - 0.7), (x + 4.0, y - 2.2), (x + 4.0, y - 3.5))
        self.arrow((x + 2.6, y - 1.15), (x + 3.7, y - 1.97), head=0.8)
        return (x, y), (x + 4.0, y + 3.5), (x + 4.0, y - 3.5)

    # ---------- graph helper ----------
    def axes(self, ox, oy, x0, x1, y0, y1, xl="", yl=""):
        self.arrow((ox + x0, oy), (ox + x1, oy), head=0.7)
        self.arrow((ox, oy + y0), (ox, oy + y1), head=0.7)
        if xl:
            self.text(ox + x1 + 0.4, oy - 1.4, xl, "r", size=self.fs - 0.6)
        if yl:
            self.text(ox + 0.8, oy + y1 - 0.4, yl, "l", size=self.fs - 0.6)

    def curve(self, pts, color=None, width=None, dash=False):
        c = self.c
        if color:
            c.setStrokeColor(color)
        if width:
            c.setLineWidth(width)
        self.wire(*pts, dash=dash)
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.55)

    def block(self, x, y, w, h, label, size=None):
        self.c.setFillColor(colors.white)
        self.c.rect(x * mm, y * mm, w * mm, h * mm, stroke=1, fill=1)
        self.c.setFillColor(colors.black)
        self.text(x + w / 2, y + h / 2, label, "c", size=size)
