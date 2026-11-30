"""Cheatsheet framework: dense multi-column A4 exam sheets with reportlab.

Usage (see example.py):

    from framework import Sheet, Page

    def content(sh):
        st = []
        st += sh.section("1 · Topic", [("V = IR", "Ohm's law"), ("note row",)])
        st += sh.figure_section("2 · Circuit", [(draw_fn, 20)], rows=[...])
        st += sh.next_column()
        return st

    sheet = Sheet("out.pdf", [Page("Course · Part", "constants line", layout="full")])
    fs = sheet.fit(content)          # largest font size that keeps the page count
"""
import glob
import os
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, FrameBreak, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

# ---------------------------------------------------------------- style constants
DARK = colors.HexColor("#222222")
MEANING = colors.HexColor("#333333")
ROWLINE = colors.HexColor("#bbbbbb")
BLUE = colors.HexColor("#1f6fd1")
ORANGE = colors.HexColor("#d1561f")

MARGIN = 5 * mm
GUTTER = 2.2 * mm
TITLE_H = 5.2 * mm
SECTION_GAP = 1.6 * mm


# ---------------------------------------------------------------- fonts
def _find_fonts():
    """Return {style: path} for DejaVu Sans Condensed (or DejaVu Sans as fallback)."""
    dirs = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu",
            "/Library/Fonts", os.path.expanduser("~/Library/Fonts"),
            "C:/Windows/Fonts", os.path.expanduser("~/.fonts"),
            os.path.join(os.path.dirname(__file__), "fonts")]
    try:
        import matplotlib
        dirs.append(os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf"))
    except ImportError:
        pass
    for family in ("DejaVuSansCondensed", "DejaVuSans"):
        names = {"C": f"{family}.ttf", "CB": f"{family}-Bold.ttf",
                 "CI": f"{family}-Oblique.ttf", "CBI": f"{family}-BoldOblique.ttf"}
        for d in dirs:
            found = {k: os.path.join(d, v) for k, v in names.items()}
            if all(os.path.exists(p) for p in found.values()):
                return found
    hits = glob.glob("/usr/share/fonts/**/DejaVuSans*.ttf", recursive=True)
    raise FileNotFoundError(
        "DejaVu fonts not found. Install fonts-dejavu (Linux), pip install matplotlib, "
        f"or copy the four DejaVuSansCondensed*.ttf files into ./fonts. Seen: {hits[:4]}")


_FONTS_DONE = False


def register_fonts():
    global _FONTS_DONE
    if _FONTS_DONE:
        return
    for name, path in _find_fonts().items():
        pdfmetrics.registerFont(TTFont(name, path))
    registerFontFamily("C", normal="C", bold="CB", italic="CI", boldItalic="CBI")
    _FONTS_DONE = True


# ---------------------------------------------------------------- text helpers
def sub(s):
    """X_abc -> X<sub>abc</sub>. Separate adjacent symbols (R_1·R_2) and space out '+' in brackets."""
    return re.sub(r"_([A-Za-z0-9,+−]+)", r"<sub>\1</sub>", s)


# ---------------------------------------------------------------- figure box
class Box(Flowable):
    """Bordered drawing area with an optional dark header bar.
    draw_fn(canvas, width_pt, body_height_pt, fs) draws in the body (origin bottom-left)."""

    def __init__(self, title, width, height, fs, draw_fn):
        super().__init__()
        self.title, self.width, self.height, self.fs, self.draw_fn = title, width, height, fs, draw_fn

    @staticmethod
    def header_h(fs):
        return (fs + 1.2) * 1.2 + 1.0

    def wrap(self, aw, ah):
        return self.width, self.height

    def draw(self):
        c = self.canv
        hh = self.header_h(self.fs) if self.title else 0
        if self.title:
            c.setFillColor(DARK)
            c.rect(0, self.height - hh, self.width, hh, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("CB", self.fs + 1.2)
            c.drawString(1.2, self.height - hh + 2.0, self.title)
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.6)
        c.rect(0, 0, self.width, self.height, stroke=1, fill=0)
        c.setFillColor(colors.black)
        c.saveState()
        self.draw_fn(c, self.width, self.height - hh, self.fs)
        c.restoreState()


# ---------------------------------------------------------------- pages
class Page:
    """layout: 'full' = NCOL columns full height; 'split' = top and bottom halves, NCOL columns each."""

    def __init__(self, title, constants="", layout="full", ncol=3):
        self.title, self.constants, self.layout, self.ncol = title, constants, layout, ncol


class Sheet:
    def __init__(self, out_path, pages, pagesize=A4):
        register_fonts()
        self.out, self.pages, self.pagesize = out_path, pages, pagesize
        self.fs = 6.8
        PW, _ = pagesize
        self.colw = (PW - 2 * MARGIN - (pages[0].ncol - 1) * GUTTER) / pages[0].ncol

    # ---- styles
    def _styles(self):
        fs, ld = self.fs, self.fs * 1.32
        return dict(
            F=ParagraphStyle("f", fontName="CB", fontSize=fs, leading=ld),
            M=ParagraphStyle("m", fontName="C", fontSize=fs, leading=ld, textColor=MEANING),
            H=ParagraphStyle("h", fontName="CB", fontSize=fs + 1.2, leading=(fs + 1.2) * 1.2,
                             textColor=colors.white),
            N=ParagraphStyle("n", fontName="CI", fontSize=fs - 0.3, leading=ld, textColor=MEANING),
        )

    # ---- building blocks for content functions
    def table(self, rows, wf=0.56, title=None):
        """rows: (formula, meaning) pairs, or 1-tuples for full-width italic notes."""
        S = self._styles()
        data, st = [], [("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 1.2),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 1.2),
                        ("TOPPADDING", (0, 0), (-1, -1), 0.5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4)]
        off = 0
        if title:
            data.append([Paragraph(title, S["H"]), ""])
            st += [("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (1, 0), DARK)]
            off = 1
        for i, r in enumerate(rows):
            if len(r) == 1:
                data.append([Paragraph(sub(r[0]), S["N"]), ""])
                st.append(("SPAN", (0, i + off), (1, i + off)))
            else:
                data.append([Paragraph(sub(r[0]), S["F"]), Paragraph(sub(r[1]), S["M"])])
        if rows:
            st.append(("LINEBELOW", (0, off), (-1, -1), 0.25, ROWLINE))
        st.append(("BOX", (0, 0), (-1, -1), 0.6, colors.black))
        t = Table(data, colWidths=[self.colw * wf, self.colw * (1 - wf)])
        t.setStyle(TableStyle(st))
        return t

    def section(self, title, rows, wf=0.56):
        """Header bar + formula rows, kept together."""
        return [KeepTogether([self.table(rows, wf, title)]), Spacer(1, SECTION_GAP)]

    def figure_section(self, title, figs, rows=None, wf=0.56):
        """figs: [(draw_fn, body_height_mm), ...]; first gets the header bar. Rows go underneath."""
        items = []
        for k, (fn, h) in enumerate(figs):
            hh = Box.header_h(self.fs) if k == 0 else 0
            items.append(Box(title if k == 0 else None, self.colw, h * mm + hh, self.fs, fn))
        if rows:
            items.append(self.table(rows, wf))
        return [KeepTogether(items), Spacer(1, SECTION_GAP)]

    @staticmethod
    def next_column():
        return [FrameBreak()]

    def next_page(self, index):
        return [NextPageTemplate(f"p{index}"), PageBreak()]

    # ---- page templates
    def _templates(self):
        PW, PH = self.pagesize
        top = PH - MARGIN
        half = PH / 2
        temps = []
        for idx, pg in enumerate(self.pages):
            colw = (PW - 2 * MARGIN - (pg.ncol - 1) * GUTTER) / pg.ncol
            xs = [MARGIN + i * (colw + GUTTER) for i in range(pg.ncol)]
            if pg.layout == "split":
                h1 = top - TITLE_H - (half + 2 * mm)
                frames = [Frame(x, half + 2 * mm, colw, h1, leftPadding=0, rightPadding=0,
                                topPadding=0, bottomPadding=0) for x in xs]
                frames += [Frame(x, MARGIN, colw, half - 2 * mm - MARGIN, leftPadding=0,
                                 rightPadding=0, topPadding=0, bottomPadding=0) for x in xs]
            else:
                frames = [Frame(x, MARGIN, colw, top - TITLE_H - MARGIN, leftPadding=0,
                                rightPadding=0, topPadding=0, bottomPadding=0) for x in xs]

            def deco(c, doc, pg=pg):
                c.saveState()
                c.setFont("CB", 8)
                c.drawString(MARGIN, top - 3.4 * mm, pg.title)
                c.setFont("C", 6.2)
                c.drawRightString(PW - MARGIN, top - 3.4 * mm, pg.constants)
                c.setLineWidth(0.8)
                c.line(MARGIN, top - TITLE_H + 0.6 * mm, PW - MARGIN, top - TITLE_H + 0.6 * mm)
                if pg.layout == "split":
                    c.setLineWidth(0.4)
                    c.setStrokeColor(colors.grey)
                    c.line(MARGIN, half, PW - MARGIN, half)
                c.restoreState()

            temps.append(PageTemplate(id=f"p{idx}", frames=frames, onPage=deco))
        return temps

    # ---- build
    def build(self, content_fn, fs=None, out_path=None):
        """content_fn(sheet) -> list of flowables. Returns the page count."""
        if fs:
            self.fs = fs
        doc = BaseDocTemplate(out_path or self.out, pagesize=self.pagesize, leftMargin=0,
                              rightMargin=0, topMargin=0, bottomMargin=0)
        doc.addPageTemplates(self._templates())
        doc.build(content_fn(self))
        return doc.page

    def fit(self, content_fn, sizes=(8.0, 7.6, 7.3, 7.0, 6.8, 6.6, 6.4, 6.2, 6.0, 5.8, 5.6)):
        """Build at decreasing sizes; keep the largest that fits on len(pages) pages."""
        target = len(self.pages)
        for fs in sizes:
            if self.build(content_fn, fs) <= target:
                print(f"fits at {fs} pt")
                return fs
        print(f"does not fit even at {sizes[-1]} pt; trim content or add a page")
        return sizes[-1]
