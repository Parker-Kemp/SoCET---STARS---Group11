"""
Part 4b: Inside COMPUTE, one tile going through the systolic array.

Matches the RTL (output-stationary): A values enter from the left and move
right, B values enter from the top and move down. Row i and column j start
i (or j) cycles late (the shift registers), so the right pair meets in every
cell. Each cell does sum += a * b and keeps its own sum.

Shown on a 4x4 array so the numbers are readable; ours is 8x8.

Render:  manim -pql part4_systolic.py SystolicTile
"""

from common import *

N = 4
CELL = 0.85
QSTEP = 0.42  # spacing of values still waiting outside the array

A_VALS = [[1, 2, 0, 1],
          [0, 1, 3, 2],
          [2, 0, 1, 1],
          [1, 1, 0, 2]]
B_VALS = [[2, 1, 0, 1],
          [1, 0, 2, 1],
          [0, 3, 1, 0],
          [1, 1, 0, 2]]

A_COLOR = LIGHT_BLUE
B_COLOR = GREEN


class SystolicTile(StageScene):
    def construct(self):
        title = self.header("Inside COMPUTE: the systolic array")

        self.grid_ul = np.array([-0.2, 0.2, 0])  # top-left corner of the array

        cells = VGroup()
        for i in range(N):
            for j in range(N):
                sq = Square(CELL, color=BLUE, stroke_width=2).set_fill(BLUE, 0.08)
                sq.move_to(self.cell_center(i, j))
                cells.add(sq)
        cells_label = T("4×4 array (ours is 8×8)", 20, LIGHT_BLUE).next_to(cells, DOWN, buff=0.2)

        self.play(Write(title), run_time=0.8)
        self.play(LaggedStart(*[Create(c) for c in cells], lag_ratio=0.04), FadeIn(cells_label), run_time=1.2)

        # ---------- one cell, up close ----------
        pe = self.pe_diagram().scale(0.85).move_to([5.0, -1.95, 0])
        pick = cells[0].copy().set_stroke(GOLD, 4)
        link = DashedLine(cells[0].get_corner(DR), pe[0].get_left(), color=GOLD, stroke_width=2, dash_length=0.08)
        self.play(Create(pick))
        self.play(Create(link), FadeIn(pe, shift=LEFT * 0.3))
        self.stage()
        self.play(FadeOut(pick), FadeOut(link))

        # ---------- the tiles arrive as a staircase ----------
        self.t = -1
        a_tok = {}
        b_tok = {}
        for i in range(N):
            for k in range(N):
                a_tok[(i, k)] = T(str(A_VALS[i][k]), 22, A_COLOR, weight=BOLD).move_to(self.a_pos(i, k, self.t))
        for k in range(N):
            for j in range(N):
                b_tok[(k, j)] = T(str(B_VALS[k][j]), 22, B_COLOR, weight=BOLD).move_to(self.b_pos(k, j, self.t))
        a_lbl = T("A tile", 22, A_COLOR).next_to(self.a_pos(N - 1, N - 1, -1), DOWN, buff=0.45)
        b_lbl = T("B tile", 22, B_COLOR).next_to(self.b_pos(N - 1, 0, -1), LEFT, buff=0.35)
        stair = T("each row and column\nstarts one cycle later", 20, CHALK, line_spacing=0.8)
        stair.move_to([-4.3, 2.3, 0])

        self.play(LaggedStart(*[FadeIn(m) for m in a_tok.values()], lag_ratio=0.03),
                  LaggedStart(*[FadeIn(m) for m in b_tok.values()], lag_ratio=0.03),
                  FadeIn(a_lbl), FadeIn(b_lbl), run_time=1.2)
        self.play(FadeIn(stair))
        self.stage()
        self.play(FadeOut(stair), FadeOut(a_lbl), FadeOut(b_lbl))

        # ---------- run it, cycle by cycle ----------
        sums = [[0] * N for _ in range(N)]
        sum_mobs = {}
        for i in range(N):
            for j in range(N):
                m = T("0", 18, GOLD).move_to(self.cell_center(i, j) + [0.2, -0.24, 0])
                sum_mobs[(i, j)] = m
        self.play(FadeIn(VGroup(*sum_mobs.values())), run_time=0.4)

        cyc = T("cycle 0", 28, GOLD).move_to([5.0, 0.9, 0])
        busy = T("busy cells: 0 / 16", 22, CHALK).next_to(cyc, DOWN, buff=0.25)
        self.play(FadeIn(cyc), FadeIn(busy))

        last_cycle = 3 * (N - 1)
        for t in range(0, last_cycle + 2):
            slow = t < 2
            moves = []
            leaving = []
            for (i, k), m in a_tok.items():
                if m is None:
                    continue
                j = t - i - k
                if j >= N:
                    leaving.append(m)
                    moves.append(FadeOut(m, shift=RIGHT * 0.4))
                else:
                    moves.append(m.animate.move_to(self.a_pos(i, k, t)))
            for (k, j), m in b_tok.items():
                if m is None:
                    continue
                i = t - j - k
                if i >= N:
                    leaving.append(m)
                    moves.append(FadeOut(m, shift=DOWN * 0.4))
                else:
                    moves.append(m.animate.move_to(self.b_pos(k, j, t)))
            for key in [k for k, m in a_tok.items() if m in leaving]:
                a_tok[key] = None
            for key in [k for k, m in b_tok.items() if m in leaving]:
                b_tok[key] = None

            # which cells do a multiply-add this cycle
            active = []
            for i in range(N):
                for j in range(N):
                    k = t - i - j
                    if 0 <= k < N:
                        active.append((i, j, k))

            light = []
            for idx, c in enumerate(cells):
                i, j = divmod(idx, N)
                on = any(a == i and b == j for a, b, _ in active)
                light.append(c.animate.set_fill(BLUE, 0.6 if on else 0.08))

            new_cyc = T(f"cycle {t + 1}", 28, GOLD).move_to(cyc)
            new_busy = T(f"busy cells: {len(active)} / 16", 22, CHALK).move_to(busy)
            self.play(*moves, *light, Transform(cyc, new_cyc), Transform(busy, new_busy),
                      run_time=1.0 if slow else 0.55)

            upd = []
            for i, j, k in active:
                sums[i][j] += A_VALS[i][k] * B_VALS[k][j]
                new = T(str(sums[i][j]), 18, GOLD).move_to(sum_mobs[(i, j)])
                upd.append(Transform(sum_mobs[(i, j)], new))
            if upd:
                self.play(*upd, run_time=0.5 if slow else 0.25)
            if t == 0:
                self.stage()
        self.play(*[c.animate.set_fill(BLUE, 0.08) for c in cells], run_time=0.3)
        self.stage()

        # ---------- check one answer ----------
        self.play(*[m.animate.scale(1.35).move_to(self.cell_center(i, j)) for (i, j), m in sum_mobs.items()],
                  run_time=0.6)
        c00 = cells[0].copy().set_stroke(GOLD, 5)
        row = " + ".join(f"{A_VALS[0][k]}×{B_VALS[k][0]}" for k in range(N))
        check = VGroup(
            T("top-left cell:", 22, CHALK),
            T(row, 22, CHALK),
            T(f"= {sums[0][0]}", 26, GOLD, weight=BOLD),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([-4.3, 0.9, 0])
        self.play(Create(c00), FadeIn(check, shift=RIGHT * 0.2))
        idle = T("cells sat idle while values\nrippled in and out", 20, DIM, line_spacing=0.8)
        idle.move_to([-4.3, -0.6, 0])
        self.play(FadeIn(idle))
        self.stage()

        # ---------- ours is 8x8 ----------
        everything = VGroup(cells, *sum_mobs.values(), c00, check, cells_label, pe, cyc, busy, idle)
        self.play(FadeOut(everything), run_time=0.6)
        big = cell_grid(8, 8, 0.6, BLUE, stroke=2, fill_opacity=0.08).move_to(DOWN * 0.35)
        big_lbl = T("ours: 8×8 = 64 cells, same idea", 26, LIGHT_BLUE).next_to(big, DOWN, buff=0.25)
        self.play(LaggedStart(*[Create(c) for c in big], lag_ratio=0.01), FadeIn(big_lbl), run_time=1.2)
        for _ in range(2):
            anims = []
            for idx, sq in enumerate(big):
                r, c = divmod(idx, 8)
                anims.append(Succession(Wait((r + c) * 0.07),
                                        sq.animate(run_time=0.2).set_fill(BLUE, 0.75),
                                        Wait(0.4),
                                        sq.animate(run_time=0.3).set_fill(BLUE, 0.08)))
            self.play(AnimationGroup(*anims), run_time=2.2)
        self.stage(1.0)

    # ---------- positions ----------
    def cell_center(self, i, j):
        return self.grid_ul + np.array([(j + 0.5) * CELL, -(i + 0.5) * CELL, 0])

    def col_x(self, p):
        """x of column p; p < 0 means still waiting to the left (packed closer)."""
        if p >= 0:
            return self.grid_ul[0] + (p + 0.5) * CELL
        return self.grid_ul[0] + (p + 0.5) * QSTEP - 0.15

    def row_y(self, p):
        if p >= 0:
            return self.grid_ul[1] - (p + 0.5) * CELL
        return self.grid_ul[1] - (p + 0.5) * QSTEP + 0.15

    def a_pos(self, i, k, t):
        j = t - i - k
        return np.array([self.col_x(j) - (0.2 if j >= 0 else 0), self.grid_ul[1] - (i + 0.5) * CELL, 0])

    def b_pos(self, k, j, t):
        i = t - j - k
        return np.array([self.grid_ul[0] + (j + 0.5) * CELL + (0.12 if i >= 0 else 0), self.row_y(i) + (0.2 if i >= 0 else 0), 0])

    def pe_diagram(self):
        box = RoundedRectangle(corner_radius=0.12, width=2.7, height=1.6, color=GOLD, stroke_width=3)
        body = T("sum += a × b", 22, CHALK).move_to(box)
        a_in = Arrow(box.get_left() + LEFT * 0.8, box.get_left(), buff=0, color=A_COLOR, stroke_width=3)
        a_out = Arrow(box.get_right(), box.get_right() + RIGHT * 0.6, buff=0, color=A_COLOR, stroke_width=3)
        b_in = Arrow(box.get_top() + UP * 0.6, box.get_top(), buff=0, color=B_COLOR, stroke_width=3)
        b_out = Arrow(box.get_bottom(), box.get_bottom() + DOWN * 0.6, buff=0, color=B_COLOR, stroke_width=3)
        la = T("a", 22, A_COLOR).next_to(a_in, UP, buff=0.05)
        lb = T("b", 22, B_COLOR).next_to(b_in, LEFT, buff=0.08)
        note = T("passes a right, b down", 18, DIM).next_to(b_out, DOWN, buff=0.1)
        return VGroup(box, body, a_in, a_out, b_in, b_out, la, lb, note)
