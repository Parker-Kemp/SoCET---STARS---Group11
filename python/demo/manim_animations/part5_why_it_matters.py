"""
Part 5: Why it matters. Speedup over a sequential design and utilization
of the 64 cells, shown as one linked pair.

No measured numbers needed: with MEASURED = None the scene shows "X×" and
"Y%". Once the board numbers are in, set MEASURED to the totals from the
benchmark table, e.g. (36096, 1233), and re-render. Speedup and utilization
are both worked out from those two counts, so they always agree.

Render:  manim -pql part5_why_it_matters.py WhyItMatters
"""

from common import *

MEASURED = None  # (useful multiply-adds, compute cycles), e.g. (36096, 1233). None = placeholders
SPEEDUP = MEASURED[0] / MEASURED[1] if MEASURED else None
CELLS = 64

BAR_LEN = 8.0  # screen length of the sequential bar
BAR_H = 0.38


class WhyItMatters(StageScene):
    def construct(self):
        title = self.header("Why it matters")
        self.play(Write(title), run_time=0.8)

        bar_x0 = -2.6
        rows_y = [0.35, -0.75, -1.85]

        # ---------- the job ----------
        dots = VGroup(*[Dot(radius=0.06, color=CHALK) for _ in range(64)]).arrange_in_grid(8, 8, buff=0.12)
        dots.move_to([0.0, 2.35, 0])
        job = T("a job of N multiply-adds", 22, CHALK).next_to(dots, RIGHT, buff=0.4)
        self.play(FadeIn(dots, lag_ratio=0.02), FadeIn(job), run_time=1.0)

        axis = Arrow([bar_x0, -2.55, 0], [bar_x0 + BAR_LEN + 0.5, -2.55, 0], buff=0, color=DIM,
                     stroke_width=2, max_tip_length_to_length_ratio=0.02)
        axis_lbl = T("compute cycles", 18, DIM).next_to(axis, DOWN, buff=0.1).align_to(axis, RIGHT)
        self.play(Create(axis), FadeIn(axis_lbl), run_time=0.5)

        # ---------- sequential: one multiplier ----------
        seq_unit = VGroup(
            Square(0.5, color=RED, stroke_width=3).set_fill(RED, 0.35),
            T("1 multiplier", 20, RED),
        ).arrange(RIGHT, buff=0.3).move_to([bar_x0 - 2.3, rows_y[0], 0])
        seq_bar = Rectangle(width=BAR_LEN, height=BAR_H, stroke_width=0).set_fill(RED, 0.85)
        seq_bar.move_to([bar_x0 + BAR_LEN / 2, rows_y[0], 0])
        seq_lbl = T("N cycles", 20, CHALK).next_to(seq_bar, RIGHT, buff=0.15)
        self.play(FadeIn(seq_unit))
        flying = dots.copy()
        self.play(
            LaggedStart(*[d.animate.move_to(seq_unit[0]).set_opacity(0) for d in flying], lag_ratio=0.06),
            GrowFromEdge(seq_bar, LEFT, rate_func=linear),
            run_time=3.0,
        )
        self.remove(flying)
        self.play(FadeIn(seq_lbl))
        self.stage()

        # ---------- our array, best case ----------
        arr = cell_grid(8, 8, 0.11, BLUE, stroke=1, fill_opacity=0.3)
        arr_unit = VGroup(arr, T("64 cells", 20, LIGHT_BLUE)).arrange(RIGHT, buff=0.3)
        arr_unit.move_to([bar_x0 - 2.3, rows_y[1], 0]).align_to(seq_unit, LEFT)
        best_len = BAR_LEN / CELLS
        best_bar = Rectangle(width=best_len, height=BAR_H, stroke_width=0).set_fill(BLUE, 1)
        best_bar.move_to([bar_x0 + best_len / 2, rows_y[1], 0])
        best_lbl = T("best case: N ÷ 64 cycles  →  64× faster", 20, CHALK).next_to(best_bar, RIGHT, buff=0.2)
        self.play(FadeIn(arr_unit))
        flying = dots.copy()
        self.play(*[d.animate.move_to(arr[i]).set_opacity(0) for i, d in enumerate(flying)],
                  arr.animate.set_fill(BLUE, 0.9), run_time=0.8)
        self.remove(flying)
        self.play(GrowFromEdge(best_bar, LEFT), arr.animate.set_fill(BLUE, 0.3), FadeIn(best_lbl), run_time=0.6)
        self.stage()

        # ---------- reality ----------
        real_unit = T("what we get", 20, LIGHT_BLUE).move_to([bar_x0 - 2.3, rows_y[2], 0]).align_to(seq_unit, LEFT)
        if SPEEDUP:
            real_len = BAR_LEN / SPEEDUP
            real_bar = Rectangle(width=real_len, height=BAR_H, stroke_width=0).set_fill(BLUE, 1)
            real_txt = f"{SPEEDUP:.1f}× faster"
        else:
            real_len = BAR_LEN / 20  # just a sketch until the board numbers are in
            real_bar = DashedVMobject(Rectangle(width=real_len, height=BAR_H, color=BLUE, stroke_width=3),
                                      num_dashes=14)
            real_txt = "X× faster"
        real_bar.move_to([bar_x0 + real_len / 2, rows_y[2], 0])
        real_lbl = T(real_txt, 22, GOLD, weight=BOLD).next_to(real_bar, RIGHT, buff=0.2)
        self.play(FadeIn(real_unit), Create(real_bar), FadeIn(real_lbl))
        self.stage()

        # ---------- why not 64x: idle cells ----------
        self.play(*[FadeOut(m) for m in (dots, job)], run_time=0.4)
        chart = self.busy_chart().move_to([3.6, 2.05, 0])
        self.play(FadeIn(chart[0]), FadeIn(chart[2]), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(s) for s in chart[1]], lag_ratio=0.004), run_time=1.5)
        why = T("cells wait while values ripple\nin and out, and padded zeros\nare wasted work",
                20, CHALK, line_spacing=0.8).move_to([-2.4, 2.35, 0])
        self.play(FadeIn(why))
        self.stage()

        # ---------- the linked pair ----------
        util_txt = f"{MEASURED[0] / (CELLS * MEASURED[1]) * 100:.1f}%" if MEASURED else "Y%"
        f1 = T("Speedup  =  useful multiply-adds  ÷  compute cycles", 24, CHALK)
        f2 = T("Utilization  =  Speedup  ÷  64", 24, CHALK)
        f3 = T(f"64× best case,  busy {util_txt} of the time  →  {real_txt}", 26, GOLD, weight=BOLD)
        formulas = VGroup(f1, f2, f3).arrange(DOWN, buff=0.3).move_to(DOWN * 0.5)
        panel = SurroundingRectangle(formulas, color=DIM, buff=0.35, corner_radius=0.12).set_fill(BG, 0.97)
        everything_else = VGroup(seq_unit, seq_bar, seq_lbl, arr_unit, best_bar, best_lbl,
                                 real_unit, real_bar, real_lbl, axis, axis_lbl, chart, why)
        self.play(everything_else.animate.set_opacity(0.15), FadeIn(panel), run_time=0.6)
        self.play(FadeIn(f1, shift=UP * 0.1))
        self.play(FadeIn(f2, shift=UP * 0.1))
        self.play(FadeIn(f3, scale=1.1))
        self.stage(1.0)

    def busy_chart(self):
        """Busy/idle map of the 4x4 example from part 4: rows = cells, columns = cycles."""
        n, cycles, s = 4, 10, 0.13
        squares = VGroup()
        busy = 0
        for cell in range(n * n):
            i, j = divmod(cell, n)
            for t in range(cycles):
                on = 0 <= t - i - j < n
                busy += on
                sq = Square(s, stroke_width=0.6, color=BG).set_fill(BLUE if on else FAINT, 1 if on else 0.6)
                sq.move_to([t * s, -cell * s, 0])
                squares.add(sq)
        frame_lbl = T("4×4 example from before", 18, DIM)
        result = T(f"busy {busy} of {n * n * cycles} cell-cycles = {busy / (n * n * cycles):.0%}", 18, GOLD)
        squares.move_to(ORIGIN)
        frame_lbl.next_to(squares, UP, buff=0.12)
        axes = VGroup(T("cycles →", 14, DIM).next_to(squares, DOWN, buff=0.05).align_to(squares, LEFT),
                      T("cells", 14, DIM).rotate(PI / 2).next_to(squares, LEFT, buff=0.08))
        result.next_to(squares, RIGHT, buff=0.25)
        return VGroup(VGroup(frame_lbl, axes), squares, result)
