"""
Part 3: The systolic array (Barry's part).

Slides (one click each with manim-slides). Section, then what's on screen:

  THE CELL
   1. the whole 8x8 grid: 64 processing elements (PEs)
   2. zoom on one cell: running_sum stacked on out_reg, a + flag in from the left, b from the top
   3. four cycles in that cell: running_sum += a x b, then a and b move on (ends at 5 = C[0][0] from part 2)
   4. the next flag: the finished 5 drops into out_reg, a new sum starts right away

  ONE MULTIPLY
   5. how the grid is built: the two generate loops in array_grid.sv
   6. one 8x8 multiply: A and B waiting outside as a staircase
   7. the first cycle: only the corner cell is busy
   8. the full run, with the busy fraction per cycle charted
   9. what that means: peak 48/64, average 36% over 22 cycles

  STAGGERING
  10. memory hands over a whole column of A and row of B at once
  11. shift registers (row i delayed by i) turn that into the staircase
  12. shift_reg.sv

  HAND-OFF
  13. real matrices are up to 256 x 256: hand-off to the tiling controller

Matches the RTL: rtl/systolic_array/{pe_cell, array_grid, shift_reg, systolic_array}.sv.
The code on slides 5 and 12 is read straight from those files, so it stays in sync.

Render:  manim -pql part3_systolic.py Systolic
Slides:  SLIDES=1 manim-slides render part3_systolic.py Systolic
"""

import textwrap

from pygments.style import Style
from pygments.token import (Comment, Keyword, Name, Number, Operator, Punctuation,
                            String, Text as PText)

from common import *

A_COLOR = LIGHT_BLUE
B_COLOR = GREEN
C_COLOR = GOLD
TEAL = "#5CD0B3"
ORANGE = "#F0AC5F"

AS = 8  # our array is 8 x 8

# same matrices as part 2, so the zoomed cell ends at C[0][0] = 5
A_VALS = [[1, 2, 0, 1],
          [0, 1, 3, 2],
          [2, 0, 1, 1],
          [1, 1, 0, 2]]
B_VALS = [[2, 1, 0, 1],
          [1, 0, 2, 1],
          [0, 3, 1, 0],
          [1, 1, 0, 2]]

# ---------------------------------------------------------------------------
# code on screen
# ---------------------------------------------------------------------------
RTL = Path(__file__).resolve().parents[3] / "rtl" / "systolic_array"

_fonts = set(manimpango.list_fonts())
MONO = next((f for f in ("Menlo", "SF Mono", "DejaVu Sans Mono") if f in _fonts), "Monospace")


class DeckCode(Style):
    """Syntax colors that sit with the deck: blue keywords, teal types, orange numbers, grey comments."""
    background_color = "#0D0D0D"
    styles = {
        PText: "#E8E8E8",
        Name: "#E8E8E8",
        Punctuation: "#A0A0A0",
        Operator: "#A0A0A0",
        Keyword: BLUE,
        Keyword.Type: TEAL,
        Name.Builtin: TEAL,
        Number: ORANGE,
        String: GREEN,
        Comment: "italic #777777",
    }


def rtl_snippet(fname, first, last, skip=()):
    """Lines first..last (1-based, like the editor) of an RTL file, minus `skip`, dedented."""
    lines = (RTL / fname).read_text().splitlines()
    keep = [l for n, l in enumerate(lines[first - 1:last], start=first) if n not in skip]
    return textwrap.dedent("\n".join(keep)).rstrip()


def code_card(src, fname, size=15):
    """A code block with its file name above it. Returns VGroup(code, name); code.code_lines[i] is line i."""
    code = Code(code_string=src, language="systemverilog", formatter_style=DeckCode,
                add_line_numbers=False,
                background_config={"stroke_color": FAINT, "stroke_width": 1.5,
                                   "corner_radius": 0.12, "buff": 0.25},
                paragraph_config={"font": MONO, "font_size": size, "line_spacing": 0.55})
    name = Text(fname, font=MONO, font_size=size, color=DIM)
    name.next_to(code, UP, buff=0.12).align_to(code, LEFT).shift(RIGHT * 0.1)
    return VGroup(code, name)


def line_box(code, i, j=None, color=GOLD):
    """Box around code lines i..j (0-based, as they appear in the snippet)."""
    j = i if j is None else j
    return SurroundingRectangle(VGroup(*code.code_lines[i:j + 1]), color=color, buff=0.06,
                                stroke_width=2, corner_radius=0.05)


# ---------------------------------------------------------------------------
# isometric drawing of one cell
# ---------------------------------------------------------------------------
C30, S30 = np.cos(PI / 6), np.sin(PI / 6)


def iso(x, y, z, origin=ORIGIN):
    """3D -> screen. x runs down-right (the way a moves), y runs down-left (the way b moves), z is up."""
    return np.array(origin) + np.array([(x - y) * C30, z - (x + y) * S30, 0])


def slab(w, d, z0, h, color, origin, top_op=0.35, side_op=0.18):
    """A flat box: visible top, right (x = w) and front (y = d) faces."""
    z1 = z0 + h
    P = lambda x, y, z: iso(x, y, z, origin)
    top = Polygon(P(0, 0, z1), P(w, 0, z1), P(w, d, z1), P(0, d, z1))
    right = Polygon(P(w, 0, z0), P(w, d, z0), P(w, d, z1), P(w, 0, z1))
    front = Polygon(P(0, d, z0), P(w, d, z0), P(w, d, z1), P(0, d, z1))
    for f, op in ((right, side_op), (front, side_op * 0.6), (top, top_op)):
        f.set_stroke(color, 2).set_fill(color, op)
    return VGroup(right, front, top)


def busy_count(t, n=AS):
    """Cells doing a real multiply-add on cycle t of one n x n multiply (cell (i,j) uses k = t - i - j)."""
    return sum(1 for i in range(n) for j in range(n) if 0 <= t - i - j < n)


class Systolic(StageScene):
    skip_reversing = True

    def construct(self):
        self.title = self.header("The systolic array")
        self.play(Write(self.title), run_time=0.6)
        self.the_cell()
        self.one_multiply()
        self.staggering()
        self.hand_off()

    def retitle(self, text):
        new = self.header(text)
        self.play(FadeTransform(self.title, new), run_time=0.7)
        self.title = new

    # =====================================================================
    # THE CELL
    # =====================================================================
    def the_cell(self):
        # ---------- 1. the whole grid ----------
        grid = cell_grid(AS, AS, 0.62, BLUE, stroke=2, gap=0.08, fill_opacity=0.08).move_to(DOWN * 0.3)
        lbl = T("8 × 8 = 64 processing elements (PEs)", 24, LIGHT_BLUE).next_to(grid, DOWN, buff=0.25)
        self.play(LaggedStart(*[Create(s) for s in grid], lag_ratio=0.01), run_time=1.2)
        self.play(FadeIn(lbl, shift=UP * 0.1), run_time=0.4)
        self.stage()

        # ---------- 2. zoom on one cell ----------
        self.play(FadeOut(lbl), grid.animate.scale(0.45).move_to([-5.3, -0.6, 0]), run_time=0.8)
        self.grid = grid
        pick = grid[0].copy().set_stroke(GOLD, 4).set_fill(opacity=0)

        W = D = 1.4
        H = 0.25
        Z_TOP = 2.3
        O = np.array([0.0, -0.7, 0])
        self.O, self.W, self.D, self.H, self.Z_TOP = O, W, D, H, Z_TOP
        top = slab(W, D, Z_TOP, H, BLUE, O)
        bot = slab(W, D, 0, H, C_COLOR, O, top_op=0.22, side_op=0.12)
        zt = Z_TOP + H / 2  # height a and b travel at

        # wires through the cell: a (+ flag) along x, b along y
        a_in = Arrow(iso(-1.4, D / 2, Z_TOP + H, O), iso(0, D / 2, Z_TOP + H, O), buff=0, color=A_COLOR,
                     stroke_width=4, max_tip_length_to_length_ratio=0.15)
        b_in = Arrow(iso(W / 2, -1.4, Z_TOP + H, O), iso(W / 2, 0, Z_TOP + H, O), buff=0, color=B_COLOR,
                     stroke_width=4, max_tip_length_to_length_ratio=0.15)
        a_out = Arrow(iso(W, D / 2, zt, O), iso(W + 1.1, D / 2, zt, O), buff=0, color=A_COLOR,
                      stroke_width=4, max_tip_length_to_length_ratio=0.15)
        b_out = Arrow(iso(W / 2, D, zt, O), iso(W / 2, D + 1.1, zt, O), buff=0, color=B_COLOR,
                      stroke_width=4, max_tip_length_to_length_ratio=0.15)
        self.paths = dict(a_in=a_in, b_in=b_in, a_out=a_out, b_out=b_out)

        la = T("a + flag", 22, A_COLOR).next_to(a_in.get_start(), LEFT, buff=0.15)
        lb = T("b", 22, B_COLOR).next_to(b_in.get_start(), RIGHT, buff=0.15)

        # the hand-off path: running_sum drops into out_reg on a flag
        drop = DashedLine(iso(W, D, Z_TOP, O) + DOWN * 0.06, iso(0, 0, H, O) + UP * 0.06, color=GOLD,
                          stroke_width=2.5, dash_length=0.06).add_tip(tip_length=0.14)
        drop_lbl = T("on flag", 18, GOLD).next_to(drop, RIGHT, buff=0.12)

        # names on the right
        x_lbl = 3.0
        top_name = VGroup(T("running_sum", 24, BLUE), T("adds a × b every cycle", 16, DIM)).arrange(
            DOWN, aligned_edge=LEFT, buff=0.08)
        bot_name = VGroup(T("out_reg", 24, C_COLOR), T("holds the finished answer", 16, DIM)).arrange(
            DOWN, aligned_edge=LEFT, buff=0.08)
        top_name.move_to([x_lbl, iso(W, 0, zt, O)[1], 0], aligned_edge=LEFT)
        bot_name.move_to([x_lbl, iso(W, 0, H / 2, O)[1], 0], aligned_edge=LEFT)
        top_lead = DashedLine(iso(W, 0, zt, O) + RIGHT * 0.15, top_name.get_left() + LEFT * 0.1,
                              stroke_width=1.5, color=DIM, dash_length=0.05)
        bot_lead = DashedLine(iso(W, 0, H / 2, O) + RIGHT * 0.15, bot_name.get_left() + LEFT * 0.1,
                              stroke_width=1.5, color=DIM, dash_length=0.05)

        # values on the top faces
        self.sum_pos = iso(W / 2, D / 2, Z_TOP + H, O)
        self.out_pos = iso(W / 2, D / 2, H, O) + DOWN * 0.12
        self.sum_val = T("0", 30, CHALK, weight=BOLD).move_to(self.sum_pos)
        self.out_val = T("0", 30, C_COLOR, weight=BOLD).move_to(self.out_pos)

        zoom_l1 = DashedLine(pick.get_corner(UR), iso(0, 0, Z_TOP + H, O), color=GOLD, stroke_width=1.2,
                             stroke_opacity=0.5, dash_length=0.06)
        zoom_l2 = DashedLine(pick.get_corner(DR), iso(0, D, 0, O), color=GOLD, stroke_width=1.2,
                             stroke_opacity=0.5, dash_length=0.06)
        self.zoom_lines = VGroup(pick, zoom_l1, zoom_l2)

        self.play(Create(pick), run_time=0.4)
        self.play(Create(zoom_l1), Create(zoom_l2),
                  TransformFromCopy(pick, bot), run_time=0.7)
        self.play(TransformFromCopy(pick, top), run_time=0.6)
        self.play(GrowArrow(a_in), GrowArrow(b_in), FadeIn(la), FadeIn(lb), run_time=0.5)
        self.play(GrowArrow(a_out), GrowArrow(b_out), run_time=0.5)
        self.play(FadeIn(top_name, shift=LEFT * 0.1), Create(top_lead),
                  FadeIn(bot_name, shift=LEFT * 0.1), Create(bot_lead),
                  FadeIn(self.sum_val), FadeIn(self.out_val), run_time=0.6)
        self.play(Create(drop), FadeIn(drop_lbl), run_time=0.5)
        self.cell = VGroup(top, bot, a_in, b_in, a_out, b_out, la, lb, drop, drop_lbl,
                           top_name, bot_name, top_lead, bot_lead)
        self.stage()

        # ---------- 3. four cycles in this cell ----------
        self.eq_y = -3.05
        cyc = T("cycle 1", 24, GOLD).to_corner(UR, buff=0.5)
        self.play(FadeIn(cyc), run_time=0.3)
        self.cyc = cyc
        total = 0
        for k in range(4):
            a, b = A_VALS[0][k], B_VALS[k][0]
            flag = k == 0
            if flag:
                eq = f"flag: start over,  running_sum = {a} × {b} = {a * b}"
                total = a * b
            else:
                eq = f"running_sum = {total} + {a} × {b} = {total + a * b}"
                total += a * b
            self.cell_cycle(k + 1, a, b, flag, total, eq)
        self.stage()

        # ---------- 4. the next flag ----------
        # first values of the next sum this cell works on
        self.cell_cycle(5, 3, 2, True, 6, "flag: 5 drops into out_reg,  running_sum = 3 × 2 = 6", hand_off=True)
        note = T("The answer waits in out_reg while the next sum is already running.", 22, CHALK,
                 t2c={"out_reg": C_COLOR})
        note.move_to([0, self.eq_y, 0])
        self.play(FadeOut(self.eq), FadeIn(note, shift=UP * 0.1), run_time=0.5)
        self.eq = note
        self.stage()

    def cell_cycle(self, n, a, b, flag, new_sum, eq_text, hand_off=False):
        """One clock cycle in the zoomed cell."""
        p = self.paths
        new_cyc = T(f"cycle {n}", 24, GOLD).move_to(self.cyc)
        ta = T(str(a), 30, A_COLOR, weight=BOLD).move_to(p["a_in"].point_from_proportion(0.3) + UP * 0.3)
        tb = T(str(b), 30, B_COLOR, weight=BOLD).move_to(p["b_in"].point_from_proportion(0.3) + UP * 0.3)
        movers = [ta, tb]
        if flag:
            fl = self.flag_icon().next_to(ta, UP, buff=0.06)
            movers.append(fl)
        self.play(Transform(self.cyc, new_cyc), *[FadeIn(m, scale=0.8) for m in movers], run_time=0.3)

        tail = []
        if flag:
            tail = [fl.animate.next_to(p["a_in"].get_end() + UP * 0.35, UP, buff=0.2)]
        self.play(ta.animate.move_to(p["a_in"].get_end() + UP * 0.35),
                  tb.animate.move_to(p["b_in"].get_end() + UP * 0.35), *tail, run_time=0.6)

        eq = T(eq_text, 24, CHALK, t2c={"flag": GOLD}).move_to([0, self.eq_y, 0])
        anims = [FadeIn(eq) if not hasattr(self, "eq") else FadeTransform(self.eq, eq)]
        if hand_off:
            falling = self.sum_val.copy()
            new_out = T(str(self.sum_val.text), 30, C_COLOR, weight=BOLD).move_to(self.out_pos)
            self.play(*anims, falling.animate.move_to(self.out_pos).set_color(C_COLOR),
                      FadeOut(self.out_val), run_time=0.8)
            self.remove(falling)
            self.add(new_out)
            self.out_val = new_out
            anims = []
        new_val = T(str(new_sum), 30, CHALK, weight=BOLD).move_to(self.sum_pos)
        self.play(*anims, FadeOut(ta, scale=0.5), FadeOut(tb, scale=0.5),
                  *([FadeOut(fl)] if flag else []),
                  Transform(self.sum_val, new_val),
                  Flash(self.sum_pos, color=BLUE, line_length=0.2, flash_radius=0.45), run_time=0.6)
        self.sum_val.text = str(new_sum)
        self.eq = eq

        # a and b leave for the neighbors
        oa = T(str(a), 26, A_COLOR, weight=BOLD).move_to(p["a_out"].get_start() + UP * 0.25)
        ob = T(str(b), 26, B_COLOR, weight=BOLD).move_to(p["b_out"].get_start() + UP * 0.25)
        self.play(oa.animate.move_to(p["a_out"].get_end() + UP * 0.25).set_opacity(0),
                  ob.animate.move_to(p["b_out"].get_end() + UP * 0.25).set_opacity(0), run_time=0.5)
        self.remove(oa, ob)

    def flag_icon(self, h=0.32):
        pole = Line(ORIGIN, UP * h, stroke_width=2.5, color=GOLD)
        cloth = Polygon(UP * h, UP * h * 0.55, UP * h * 0.78 + RIGHT * h * 0.6, stroke_width=0).set_fill(GOLD, 1)
        return VGroup(pole, cloth)

    # =====================================================================
    # ONE MULTIPLY
    # =====================================================================
    def one_multiply(self):
        # ---------- 5. how the grid is built ----------
        self.play(FadeOut(self.cell), FadeOut(self.sum_val), FadeOut(self.out_val), FadeOut(self.eq),
                  FadeOut(self.zoom_lines), FadeOut(self.cyc), run_time=0.5)
        self.retitle("Building the grid")

        # array_grid.sv lines 21-41, without the comment lines
        src = rtl_snippet("array_grid.sv", 21, 41, skip={27, 30, 32})
        card = code_card(src, "array_grid.sv", size=14)
        if card.width > 8.2:
            card.scale_to_fit_width(8.2)
        card.move_to([0, -0.3, 0]).to_edge(RIGHT, buff=0.35)
        code = card[0]
        self.play(self.grid.animate.scale_to_fit_width(3.6).move_to([-4.6, -0.3, 0]),
                  FadeIn(card, shift=LEFT * 0.2), run_time=0.8)

        lines = [l.strip() for l in src.splitlines()]
        i_row = next(i for i, l in enumerate(lines) if l.startswith("for (r"))
        i_col = next(i for i, l in enumerate(lines) if l.startswith("for (c"))
        i_a = next(i for i, l in enumerate(lines) if l.startswith(".a_in"))
        i_b = next(i for i, l in enumerate(lines) if l.startswith(".b_in"))

        box = line_box(code, i_row, i_col)
        self.play(Create(box), run_time=0.4)
        self.play(LaggedStart(*[sq.animate(rate_func=there_and_back).set_fill(BLUE, 0.7) for sq in self.grid],
                              lag_ratio=0.03), run_time=1.6)
        # neighbor wiring: a from the left, b from above
        box2 = VGroup(line_box(code, i_a, color=A_COLOR), line_box(code, i_b, color=B_COLOR))
        g = self.grid
        n = AS
        wires = VGroup()
        for r in range(n):
            for c in range(n - 1):
                wires.add(Line(g[r * n + c].get_right(), g[r * n + c + 1].get_left(), color=A_COLOR, stroke_width=2))
        for r in range(n - 1):
            for c in range(n):
                wires.add(Line(g[r * n + c].get_bottom(), g[(r + 1) * n + c].get_top(), color=B_COLOR,
                               stroke_width=2))
        self.play(ReplacementTransform(box, box2), Create(wires, lag_ratio=0.01), run_time=1.0)
        self.stage()
        self.play(FadeOut(card), FadeOut(box2), FadeOut(wires), run_time=0.4)

        # ---------- 6. one 8x8 multiply: the staircase ----------
        self.retitle("One 8 × 8 multiply")
        self.cell_side, self.gap = 0.36, 0.06
        self.pitch = self.cell_side + self.gap
        self.ul = np.array([-3.1, -0.05, 0])  # top-left corner of the array
        self.qstep = 0.17  # spacing of values still waiting outside
        target = cell_grid(AS, AS, self.cell_side, BLUE, stroke=2, gap=self.gap, fill_opacity=0.08)
        target.move_to(self.ul + np.array([target.width / 2, -target.height / 2, 0]))
        self.play(Transform(self.grid, target), run_time=0.6)

        tok = 0.1
        a_tok, b_tok = {}, {}
        for i in range(AS):
            for k in range(AS):
                a_tok[(i, k)] = Square(tok, stroke_width=0).set_fill(A_COLOR, 1).move_to(self.a_pos(i, k, -1))
                b_tok[(k, i)] = Square(tok, stroke_width=0).set_fill(B_COLOR, 1).move_to(self.b_pos(k, i, -1))
        a_lbl = T("A", 26, A_COLOR).next_to(self.a_pos(AS - 1, AS - 1, -1), DOWN, buff=0.35)
        b_lbl = T("B", 26, B_COLOR).next_to(self.b_pos(AS - 1, 0, -1), LEFT, buff=0.3)
        self.play(LaggedStart(*[FadeIn(m) for m in a_tok.values()], lag_ratio=0.005),
                  LaggedStart(*[FadeIn(m) for m in b_tok.values()], lag_ratio=0.005),
                  FadeIn(a_lbl), FadeIn(b_lbl), run_time=1.0)
        stair = T("row i starts i cycles late,\ncolumn j starts j cycles late", 20, DIM, line_spacing=0.8)
        stair.move_to([3.6, 1.7, 0])
        self.play(FadeIn(stair), run_time=0.4)
        self.stage()

        # ---------- 7-8. run it, with the busy fraction ----------
        n_cycles = 3 * (AS - 1) + 1  # 22
        ch_x0, ch_y0, ch_w, ch_h = 1.3, -3.0, 5.0, 2.9
        bw = ch_w / n_cycles
        x_axis = Line([ch_x0, ch_y0, 0], [ch_x0 + ch_w, ch_y0, 0], color=DIM, stroke_width=2)
        y_axis = Line([ch_x0, ch_y0, 0], [ch_x0, ch_y0 + ch_h, 0], color=DIM, stroke_width=2)
        top_line = DashedLine([ch_x0, ch_y0 + ch_h, 0], [ch_x0 + ch_w, ch_y0 + ch_h, 0], color=FAINT,
                              stroke_width=1.5, dash_length=0.06)
        y_lbls = VGroup(T("64", 16, DIM).next_to(top_line.get_start(), LEFT, buff=0.1),
                        T("0", 16, DIM).next_to(y_axis.get_start(), LEFT, buff=0.1))
        x_lbl = T("cycle", 16, DIM).next_to(x_axis, DOWN, buff=0.12)
        ch_title = T("busy cells per cycle", 18, DIM).next_to(top_line, UP, buff=0.1).align_to(top_line, LEFT)
        chart = VGroup(x_axis, y_axis, top_line, y_lbls, x_lbl, ch_title)

        cyc = T("cycle 0", 26, GOLD).move_to([3.0, 1.6, 0], aligned_edge=LEFT)
        busy = T("busy: 0 / 64", 22, CHALK).next_to(cyc, DOWN, buff=0.15, aligned_edge=LEFT)
        self.play(FadeOut(stair), FadeIn(chart), FadeIn(cyc), FadeIn(busy), run_time=0.5)

        bars = VGroup()
        for t in range(0, n_cycles + AS):
            slow = t < 1
            moves = []
            for key, m in list(a_tok.items()):
                i, k = key
                if t - i - k >= AS:
                    moves.append(FadeOut(m, shift=RIGHT * 0.2))
                    del a_tok[key]
                else:
                    moves.append(m.animate.move_to(self.a_pos(i, k, t)))
            for key, m in list(b_tok.items()):
                k, j = key
                if t - j - k >= AS:
                    moves.append(FadeOut(m, shift=DOWN * 0.2))
                    del b_tok[key]
                else:
                    moves.append(m.animate.move_to(self.b_pos(k, j, t)))
            nb = busy_count(t)
            light = [sq.animate.set_fill(BLUE, 0.75 if 0 <= t - i - j < AS else 0.08)
                     for (i, j), sq in zip([divmod(x, AS) for x in range(AS * AS)], self.grid)]
            anims = moves + light
            if t < n_cycles:
                bar = Rectangle(width=bw * 0.8, height=max(ch_h * nb / 64, 0.001), stroke_width=0)
                bar.set_fill(BLUE, 0.85).move_to([ch_x0 + (t + 0.5) * bw, ch_y0, 0], aligned_edge=DOWN)
                bars.add(bar)
                pct = round(100 * nb / 64)
                anims += [GrowFromEdge(bar, DOWN),
                          Transform(cyc, T(f"cycle {t + 1}", 26, GOLD).move_to(cyc, aligned_edge=LEFT)),
                          Transform(busy, T(f"busy: {nb} / 64  ({pct}%)", 22, CHALK).move_to(busy, aligned_edge=LEFT))]
            self.play(*anims, run_time=1.0 if slow else (0.35 if t < n_cycles else 0.2))
            if t == 0:
                self.stage()
        self.stage()

        # ---------- 9. what that means ----------
        peak = max(busy_count(t) for t in range(n_cycles))
        avg = AS ** 3 / (n_cycles * AS * AS)
        peak_line = DashedLine([ch_x0, ch_y0 + ch_h * peak / 64, 0], [ch_x0 + ch_w, ch_y0 + ch_h * peak / 64, 0],
                               color=GOLD, stroke_width=2, dash_length=0.08)
        avg_line = DashedLine([ch_x0, ch_y0 + ch_h * avg, 0], [ch_x0 + ch_w, ch_y0 + ch_h * avg, 0],
                              color=CHALK, stroke_width=2, dash_length=0.08)
        peak_t = T(f"peak {peak}/64 ({round(100 * peak / 64)}%)", 16, GOLD)
        peak_t.next_to(peak_line.get_end(), UP, buff=0.06).align_to(peak_line, RIGHT)
        avg_t = T(f"average {round(100 * avg)}%", 16, CHALK)
        avg_t.next_to(avg_line.get_end(), UP, buff=0.06).align_to(avg_line, RIGHT)
        summary = T(f"{AS ** 3} multiply-adds in {n_cycles} cycles.\nOn one multiply, the array is never full.",
                    22, CHALK, line_spacing=0.8, t2c={f"{n_cycles} cycles": GOLD})
        summary.move_to([ch_x0, cyc.get_y() - 0.1, 0], aligned_edge=LEFT)
        self.play(Create(peak_line), FadeIn(peak_t), Create(avg_line), FadeIn(avg_t), run_time=0.7)
        self.play(FadeOut(cyc), FadeOut(busy), FadeIn(summary, shift=UP * 0.1), run_time=0.4)
        self.stage()
        self.play(FadeOut(VGroup(chart, bars, peak_line, avg_line, peak_t, avg_t, summary, a_lbl, b_lbl)),
                  *[sq.animate.set_fill(BLUE, 0.08) for sq in self.grid], run_time=0.5)

    # positions for one multiply (cell (i, j) uses A[i][k] and B[k][j] on cycle t = i + j + k)
    def col_x(self, p):
        if p >= 0:
            return self.ul[0] + p * self.pitch + self.cell_side / 2
        return self.ul[0] + (p + 0.5) * self.qstep - 0.05

    def row_y(self, p):
        if p >= 0:
            return self.ul[1] - p * self.pitch - self.cell_side / 2
        return self.ul[1] - (p + 0.5) * self.qstep + 0.05

    def a_pos(self, i, k, t):
        j = t - i - k
        dx = -0.08 if j >= 0 else 0
        return np.array([self.col_x(j) + dx, self.row_y(i), 0])

    def b_pos(self, k, j, t):
        i = t - j - k
        dy = 0.08 if i >= 0 else 0
        return np.array([self.col_x(j), self.row_y(i) + dy, 0])

    # =====================================================================
    # STAGGERING
    # =====================================================================
    def staggering(self):
        # ---------- 10. memory gives a whole column at once ----------
        self.retitle("Staggering with shift registers")
        rb = 0.3  # shift register box size
        n = AS
        g = self.grid
        # make room: array moves right/down so the registers fit on the left and top
        target_ul = np.array([-0.2, -0.05, 0])
        self.play(g.animate.shift(target_ul - g.get_corner(UL)), run_time=0.6)
        self.ul = target_ul

        def a_reg(i, m):  # row i has i boxes, pipe[0] is the leftmost
            return np.array([self.ul[0] - 0.12 - (i - m - 0.5) * rb, self.row_y(i), 0])

        def b_reg(j, m):
            return np.array([self.col_x(j), self.ul[1] + 0.12 + (j - m - 0.5) * rb, 0])

        mem_x = self.ul[0] - 0.12 - n * rb - 0.55
        mem_y = self.ul[1] + 0.12 + n * rb + 0.45
        mem_a = VGroup(*[Square(0.18, stroke_width=0).set_fill(A_COLOR, 1).move_to([mem_x, self.row_y(i), 0])
                         for i in range(n)])
        mem_b = VGroup(*[Square(0.18, stroke_width=0).set_fill(B_COLOR, 1).move_to([self.col_x(j), mem_y, 0])
                         for j in range(n)])
        mem_lbl_a = T("from memory:\none column of A", 18, A_COLOR, line_spacing=0.8).next_to(mem_a, LEFT, buff=0.25)
        mem_lbl_b = T("one row of B", 18, B_COLOR).next_to(mem_b, UP, buff=0.15)
        same = T("all on the same cycle", 20, DIM).move_to([5.0, 1.2, 0])
        self.play(FadeIn(mem_a, shift=RIGHT * 0.2), FadeIn(mem_b, shift=DOWN * 0.2), FadeIn(mem_lbl_a),
                  FadeIn(mem_lbl_b), FadeIn(same), run_time=0.6)
        self.stage()

        # ---------- 11. shift registers make the staircase ----------
        regs_a = VGroup(*[Square(rb * 0.86, color=TEAL, stroke_width=1.5).move_to(a_reg(i, m))
                          for i in range(n) for m in range(i)])
        regs_b = VGroup(*[Square(rb * 0.86, color=TEAL, stroke_width=1.5).move_to(b_reg(j, m))
                          for j in range(n) for m in range(j)])
        reg_note = T("row i: a shift register\nthat is i deep", 20, TEAL, line_spacing=0.8).move_to([5.1, 1.2, 0])
        flag_note = T("the flag gets one too,\nso it stays with its row", 18, DIM, line_spacing=0.8)
        flag_note.next_to(reg_note, DOWN, buff=0.35)
        self.play(LaggedStart(*[Create(s) for s in regs_a], lag_ratio=0.02),
                  LaggedStart(*[Create(s) for s in regs_b], lag_ratio=0.02),
                  FadeOut(same), FadeIn(reg_note), run_time=1.0)
        self.play(FadeIn(flag_note), run_time=0.4)
        self.play(FadeOut(mem_a), FadeOut(mem_b), run_time=0.3)

        # values: A[i][k] leaves memory on cycle k, sits in pipe[s] for s < i, then enters the array
        def a_place(i, k, t):
            s = t - k
            if s < i:
                return a_reg(i, s)
            return np.array([self.col_x(s - i) - 0.06, self.row_y(i), 0])

        def b_place(k, j, t):
            s = t - k
            if s < j:
                return b_reg(j, s)
            return np.array([self.col_x(j), self.row_y(s - j) + 0.06, 0])

        live = {}
        for t in range(0, 11):
            anims = []
            if t < n:  # memory hands over column t of A and row t of B
                for i in range(n):
                    m = Square(0.1, stroke_width=0).set_fill(A_COLOR, 1).move_to([mem_x, self.row_y(i), 0])
                    live[("a", i, t)] = m
                    anims.append(m.animate.move_to(a_place(i, t, t)))
                for j in range(n):
                    m = Square(0.1, stroke_width=0).set_fill(B_COLOR, 1).move_to([self.col_x(j), mem_y, 0])
                    live[("b", t, j)] = m
                    anims.append(m.animate.move_to(b_place(t, j, t)))
            for key, m in list(live.items()):
                if key[0] == "a":
                    _, i, k = key
                    if k == t:
                        continue
                    if t - k - i >= n:
                        anims.append(FadeOut(m))
                        del live[key]
                    else:
                        anims.append(m.animate.move_to(a_place(i, k, t)))
                else:
                    _, k, j = key
                    if k == t:
                        continue
                    if t - k - j >= n:
                        anims.append(FadeOut(m))
                        del live[key]
                    else:
                        anims.append(m.animate.move_to(b_place(k, j, t)))
            light = [sq.animate.set_fill(BLUE, 0.75 if 0 <= t - (x // n) - (x % n) < n else 0.08)
                     for x, sq in enumerate(g)]
            self.play(*anims, *light, run_time=0.7)
        self.stage()

        # ---------- 12. the code ----------
        self.play(FadeOut(VGroup(g, regs_a, regs_b, mem_lbl_a, mem_lbl_b, reg_note, flag_note, *live.values())),
                  run_time=0.5)
        src = rtl_snippet("shift_reg.sv", 15, 30)
        card = code_card(src, "shift_reg.sv", size=15).move_to([-3.0, -0.3, 0])
        lines = [l.strip() for l in src.splitlines()]
        i0 = next(i for i, l in enumerate(lines) if l.startswith("pipe[0] <= data_in"))
        i1 = next(i for i, l in enumerate(lines) if l.startswith("pipe[i] <= pipe[i-1]"))
        hl = VGroup(line_box(card[0], i0), line_box(card[0], i1))

        # what DEPTH = 3 builds
        boxes = VGroup(*[VGroup(Square(0.75, color=TEAL, stroke_width=2.5),
                                Text(f"pipe[{m}]", font=MONO, font_size=14, color=TEAL))
                         for m in range(3)]).arrange(RIGHT, buff=0.45).move_to([3.4, 0.9, 0])
        for b in boxes:
            b[1].next_to(b[0], DOWN, buff=0.1)
        d_in = Text("data_in", font=MONO, font_size=16, color=A_COLOR).next_to(boxes, LEFT, buff=0.55)
        d_out = Text("data_out", font=MONO, font_size=16, color=A_COLOR).next_to(boxes, RIGHT, buff=0.55)
        chain = [d_in] + [b[0] for b in boxes] + [d_out]
        arrows = VGroup(*[Arrow(chain[x].get_right(), chain[x + 1].get_left(), buff=0.08, color=DIM,
                                stroke_width=2.5, max_tip_length_to_length_ratio=0.3) for x in range(4)])
        depth = T("DEPTH = 3:  out comes 3 cycles after in", 20, CHALK, t2c={"3 cycles": GOLD})
        depth.next_to(boxes, DOWN, buff=0.6)
        inst = Code(code_string=rtl_snippet("systolic_array.sv", 22, 25), language="systemverilog",
                    formatter_style=DeckCode, add_line_numbers=False,
                    background_config={"stroke_color": FAINT, "stroke_width": 1.5, "corner_radius": 0.12,
                                       "buff": 0.2},
                    paragraph_config={"font": MONO, "font_size": 15, "line_spacing": 0.55})
        inst_lbl = Text("systolic_array.sv", font=MONO, font_size=15, color=DIM)
        inst_g = VGroup(inst_lbl, inst).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        inst_g.next_to(depth, DOWN, buff=0.5)
        inst_note = T("row i gets DEPTH = i", 18, TEAL).next_to(inst, DOWN, buff=0.15)

        self.play(FadeIn(card, shift=RIGHT * 0.2), run_time=0.6)
        self.play(Create(hl), FadeIn(boxes), FadeIn(d_in), FadeIn(d_out),
                  LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.2), run_time=0.8)
        # one value through the chain
        v = Square(0.18, stroke_width=0).set_fill(A_COLOR, 1).move_to(d_in.get_left() + LEFT * 0.25)
        self.play(FadeIn(v), run_time=0.2)
        for b in boxes:
            self.play(v.animate.move_to(b[0]), run_time=0.45)
        self.play(v.animate.next_to(d_out, RIGHT, buff=0.15), FadeIn(depth), run_time=0.45)
        self.play(FadeIn(inst_g, shift=UP * 0.1), FadeIn(inst_note), run_time=0.5)
        self.stage()
        self.play(FadeOut(VGroup(card, hl, boxes, d_in, d_out, arrows, v, depth, inst_g, inst_note)), run_time=0.5)

    # =====================================================================
    # HAND-OFF
    # =====================================================================
    def hand_off(self):
        # ---------- 13. real matrices are bigger ----------
        self.retitle("Real matrices are bigger")
        g = cell_grid(AS, AS, 0.26, BLUE, stroke=1.5, gap=0.04, fill_opacity=0.08).move_to([-4.4, 0.1, 0])
        arr_lbl = T("our array: 8 × 8", 20, BLUE).next_to(g, DOWN, buff=0.2)

        tiles = 16  # drawn as 16 x 16 tiles so it reads; 256 x 256 is 32 x 32 tiles of 8 x 8
        side = 3.9
        big = grid_square(tiles, side, color=CHALK, stroke=2).move_to([2.4, 0.15, 0])
        big_lbl = T("matrices up to 256 × 256", 20, CHALK).next_to(big, DOWN, buff=0.2)
        step = side / tiles
        tile = Square(step, stroke_width=0).set_fill(GOLD, 0.85)
        tile.move_to(big.get_corner(UL) + np.array([step / 2, -step / 2, 0]))
        self.play(LaggedStart(*[Create(s) for s in g], lag_ratio=0.005), FadeIn(arr_lbl),
                  Create(big), FadeIn(big_lbl), run_time=0.9)
        self.play(FadeIn(tile), run_time=0.3)
        arrow = Arrow(tile.get_left(), g.get_right(), color=GOLD, stroke_width=3, buff=0.15)
        self.play(GrowArrow(arrow), g.animate.set_fill(GOLD, 0.3), run_time=0.6)
        for _ in range(3):
            self.play(tile.animate.shift(RIGHT * step),
                      arrow.animate.put_start_and_end_on(tile.get_left() + RIGHT * step + LEFT * 0.15,
                                                         g.get_right() + RIGHT * 0.15), run_time=0.3)

        q = T("Which tile goes in next, and how do we keep the array busy?", 24, CHALK)
        q.move_to([0, -2.85, 0])
        nxt = T("the tiling controller  →", 26, GOLD).next_to(q, DOWN, buff=0.2)
        self.play(FadeIn(q, shift=UP * 0.1), run_time=0.5)
        self.play(FadeIn(nxt, shift=RIGHT * 0.2), run_time=0.4)
        self.stage(0.6)
