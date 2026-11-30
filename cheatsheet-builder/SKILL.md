---
name: cheatsheet-builder
description: Use when building a dense, print-ready A4 exam cheatsheet PDF (formulas, short meanings, circuit diagrams, graphs) from course notes or study docs.
dependencies: python>=3.9, reportlab>=3.6
---

# Cheatsheet builder

Builds a print-ready exam cheatsheet PDF: dense 3-column pages, a dark header bar per topic, `formula | meaning` rows with thin row lines, and hand-drawn diagrams (circuits, graphs, K-maps, gate diagrams) where asked.

This folder ships the engine. Don't rewrite it.
- `framework.py`: `Sheet`, `Page`, `Box`, the styles, subscript handling, page layouts (`full` / `split`) and the font-size fitting loop.
- `schem.py`: an mm-based schematic and graph toolkit for drawing figures.
- `example.py`: a minimal working sheet showing every building block.

## Workflow

### 1. Settle the constraints
Ask, or take from context:
- **Paper and space:** usually A4. Ask how many sides are allowed, and how much space each part of the course gets (e.g. part A = one full side, part B = the other side, or a half side).
- **What each topic needs:** formulas + short meaning; a step-by-step method; a circuit + formulas; a graph + formulas; a small concept diagram; or nothing (topics the user already knows).
- **Exam version:** formulas and very short meanings only. No "watch out" notes unless asked. Small but legible text, with lines between sections.

### 2. Gather the material
- PDFs: `pdftotext -layout file.pdf out.txt`, then read them. Group the content into numbered topics that match how the user studies (T1, T2, … or Q1, Q2, …).
- If the user keeps a study doc of formulas, condense from it rather than re-deriving.
- Check every formula against the source. Fix obvious source typos with a units check, and tell the user what you changed.

### 3. Build with the framework
Copy `framework.py` and `schem.py` next to a new content script (start from `example.py`). The content script defines one function that returns flowables:

```python
from framework import Sheet, Page, BLUE, ORANGE
from schem import S

def fig_bridge(c, W, H, fs):          # draw in mm, origin = bottom-left of the box body
    s = S(c, fs - 0.5)
    ...

def content(sh):
    st = []
    st += sh.section("T1 · Topic", [("V = IR", "Ohm's law"), ("italic full-width note",)], wf=0.6)
    st += sh.figure_section("T2 · Bridge", [(fig_bridge, 22)], rows=[("R_1·R_4 = R_2·R_3", "balanced")])
    st += sh.next_column()             # force a column break (keeps columns level)
    st += sh.next_page(1)              # switch to the 2nd Page template
    return st

sheet = Sheet("cheatsheet.pdf", [Page("Course · Part A", "constants line", layout="split"),
                                 Page("Course · Part B", "constants line", layout="full")])
fs = sheet.fit(content)   # largest size (8 → 5.6 pt) that fits on len(pages) pages
```

- **`wf`** is the formula column's share of the width (0.5–0.75). Raise it when formulas wrap and meanings are short.
- **Rows:** `(formula, meaning)` pairs, or a 1-tuple for an italic full-width note.
- **Subscripts:** write `V_th`, `i_Z,max`. Superscripts use `<super>N</super>`. Separate adjacent subscripted symbols (`R_1·R_2`, not `R_1R_2`), and put spaces around `+` inside brackets (`R_3 + R_4`), or the subscripts merge.
- **Layouts:** `full` gives 3 full-height columns. `split` gives a top half and bottom half with a thin divider, and its frames fill in order: top-left → top-right → bottom-left → bottom-right.
- **Font size:** typically 6.8–7.3 pt. Once the user approves a size, keep it fixed with `sheet.build(content, fs=…)` so later additions don't change the look.

### 4. Draw figures with `schem.py`
`S(canvas, fs)` works in mm:
- **Basics:** `wire(*pts)`, `dot`, `term` (open terminal), `ground`, `arrow(a, b, color=…)`, `text(x, y, s, anchor, bold, italic, size, color)`. Text supports `_sub`.
- **Two-terminal parts** (any angle, from point a to point b): `res`, `cap`, `ind`, `vsrc` (+ at b; `ac=True` for a sine), `isrc` (arrow a → b), `diode(kind="d"|"z"|"led")` (anode a → cathode b).
- **Active parts:** `opamp(x, y, minus_top=True)` returns the pins `top`, `bot`, `inm`, `inp`, `out`. `npn(x, y)` returns B, C, E. `block(x, y, w, h, label)`.
- **Graphs:** `axes(ox, oy, x0, x1, y0, y1, xl, yl)` and `curve(pts, color, width, dash)`.

Conventions:
- Column width is about 65 mm.
- Label every component and every current direction.
- Keep at least 1 mm clearance from header bars and borders.
- Use blue and orange for current arrows and groupings. They look the same in greyscale, so mention that, or use solid vs dashed outlines.

### 5. Check before delivering
- Render with `pdftoppm -r 110 -png` (whole page) and `-r 200` crops of busy areas, and look at them. Check for overlapping labels, text clipped by borders, merged subscripts, sections split badly, and the page count.
- When adding to an existing sheet, confirm the earlier sections are unchanged.
- Verify any numbers in worked examples by computing them.

### 6. Deliver
- Save the PDF where the user keeps course files. Overwrite the same file for updates; use a new clear name if the scope changes.
- Tell the user to print at 100% / "Actual size" (not "Fit to page"), and double-sided if both sides are used.
- Keep personal data (names, student IDs in lab reports, etc.) off the sheet, and warn the user if the source files contain it.
- Keep the content script, so later updates are small edits to the row lists and section order.
