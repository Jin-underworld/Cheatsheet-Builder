"""Minimal working example. Run:  python example.py  -> example.pdf"""
from framework import Sheet, Page, BLUE
from schem import S


# ---------- a figure: draw in mm, origin = bottom-left of the box body ----------
def fig_inverting(c, W, H, fs):
    s = S(c, fs - 0.5)
    o = s.opamp(14, 11, minus_top=True)            # returns pin coordinates
    ny = o["top"][1]
    s.term(2, ny)
    s.text(1.6, ny - 1.6, "V_in", "l")
    s.res((2.5, ny), (9, ny))
    s.text(5.8, ny + 1.6, "R", "c")
    s.wire((9, ny), o["top"])
    s.dot(11, ny)
    s.wire((11, ny), (11, 18.5))
    s.res((11, 18.5), (23, 18.5))
    s.text(17, 20.1, "R_f", "c")
    s.wire((23, 18.5), (23, 11))
    s.wire(o["out"], (25.5, 11))
    s.dot(23, 11)
    s.term(26, 11)
    s.text(26.5, 12.8, "V_out", "c")
    s.wire(o["bot"], (12, o["bot"][1]))
    s.ground(12, o["bot"][1])
    s.arrow((3.5, ny - 3.2), (7.5, ny - 3.2), color=BLUE)
    s.text(5.5, ny - 4.8, "i", "c", color=BLUE)
    s.text(36, 13, "V_out = −(R_f/R)·V_in", "l", bold=True)
    s.text(36, 9.5, "golden rules: V_+ = V_−", "l")


def content(sh):
    st = []
    st += sh.section("1 · Circuit basics", [
        ("V = IR;  P = VI = I²R", "Ohm's law, power"),
        ("series R_1 + R_2;  parallel R_1·R_2/(R_1 + R_2)", "combining resistors"),
        ("q = CV;  i = C dv/dt", "capacitor"),
        ("full-width italic note rows are 1-tuples",),
    ], wf=0.62)
    st += sh.figure_section("2 · Inverting amplifier", [(fig_inverting, 22)], rows=[
        ("A_v = −R_f/R", "closed-loop gain"),
        ("R_in = R", "input resistance"),
    ], wf=0.5)
    st += sh.next_column()
    st += sh.section("3 · Next column", [("x_1 + x_2", "subscripts via underscores")])
    return st


if __name__ == "__main__":
    sheet = Sheet("example.pdf", [Page("Course · Topic", "constants · go · here", layout="split")])
    fs = sheet.fit(content)        # or: sheet.build(content, fs=6.8)
    print("built example.pdf at", fs, "pt")
