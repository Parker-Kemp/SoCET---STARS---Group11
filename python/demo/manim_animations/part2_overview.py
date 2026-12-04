"""
Part 2: Project overview.

Slides (one click each with manim-slides). This is all intro, so it moves fast:
   1. one entry of C, worked out: a row of A times a column of B
   1b. the other 15 entries, fast
   2. where it shows up (neural networks, graphics, cryptography, data processing)
   3. what we built: PC <-> UART <-> FPGA
   4. one job, start to finish: LOAD -> COMPUTE -> READBACK

Colors match part 4: A = light blue, B = green, C = gold, the array = blue.

Render:  manim -pql part2_overview.py Overview
"""

from common import *

A_COLOR = LIGHT_BLUE
B_COLOR = GREEN
C_COLOR = GOLD
TEAL = "#5CD0B3"     # TEAL_C
PURPLE = "#9A72AC"   # PURPLE_C

# same matrices as part4_systolic.py, so C[0][0] = 5 in both
A_VALS = [[1, 2, 0, 1],
          [0, 1, 3, 2],
          [2, 0, 1, 1],
          [1, 1, 0, 2]]
B_VALS = [[2, 1, 0, 1],
          [1, 0, 2, 1],
          [0, 3, 1, 0],
          [1, 1, 0, 2]]
N = 4
C_VALS = [[sum(A_VALS[i][k] * B_VALS[k][j] for k in range(N)) for j in range(N)] for i in range(N)]


def num_matrix(vals, color, dx=0.62, dy=0.58, size=26):
    """Bracketed matrix of numbers. Returns VGroup(entries, brackets); entries[i * cols + j]."""
    rows, cols = len(vals), len(vals[0])
    entries = VGroup()
    for i in range(rows):
        for j in range(cols):
            e = T(str(vals[i][j]), size, color)
            e.move_to([j * dx, -i * dy, 0])
            entries.add(e)
    entries.move_to(ORIGIN)
    h = rows * dy + 0.1
    w = cols * dx + 0.05
    tick = 0.12
    l = VMobject(stroke_color=CHALK, stroke_width=2).set_points_as_corners(
        [[-w / 2 + tick, h / 2, 0], [-w / 2, h / 2, 0], [-w / 2, -h / 2, 0], [-w / 2 + tick, -h / 2, 0]])
    r = l.copy().flip(UP, about_point=ORIGIN)
    return VGroup(entries, VGroup(l, r))


class Overview(StageScene):
    skip_reversing = True  # reversed clips are only for manim-slides present mode, not the .pptx
    def construct(self):
        self.title = self.header("Matrix multiplication")
        self.play(Write(self.title), run_time=0.6)
        self.one_picture()
        self.everywhere()
        self.system()

    def retitle(self, text):
        new = self.header(text)
        self.play(FadeTransform(self.title, new), run_time=0.7)
        self.title = new

    # =====================================================================
    # 1. how matrix multiplication works
    # =====================================================================
    def one_picture(self):
        A = num_matrix(A_VALS, A_COLOR).move_to([-4.3, 0.6, 0])
        B = num_matrix(B_VALS, B_COLOR).move_to([-0.55, 0.6, 0])
        C = num_matrix(C_VALS, C_COLOR).move_to([3.6, 0.6, 0])
        times = T("×", 34, CHALK).move_to([(A.get_right()[0] + B.get_left()[0]) / 2, 0.6, 0])
        equals = T("=", 34, CHALK).move_to([(B.get_right()[0] + C.get_left()[0]) / 2, 0.6, 0])
        names = VGroup(*[T(n, 28, col).next_to(M, DOWN, buff=0.3)
                         for n, col, M in (("A", A_COLOR, A), ("B", B_COLOR, B), ("C", C_COLOR, C))])

        self.play(FadeIn(A[1]), FadeIn(B[1]), FadeIn(C[1]), FadeIn(A[0]), FadeIn(B[0]),
                  FadeIn(times), FadeIn(equals), FadeIn(names), run_time=0.7)

        a = lambda i, k: A[0][i * N + k]
        b = lambda k, j: B[0][k * N + j]
        c = lambda i, j: C[0][i * N + j]
        row_box = lambda i: SurroundingRectangle(VGroup(*[a(i, k) for k in range(N)]), color=A_COLOR, buff=0.1)
        col_box = lambda j: SurroundingRectangle(VGroup(*[b(k, j) for k in range(N)]), color=B_COLOR, buff=0.1)
        out_box = lambda i, j: SurroundingRectangle(c(i, j), color=C_COLOR, buff=0.1)

        # one entry, worked out
        rb, cb, ob = row_box(0), col_box(0), out_box(0, 0)
        self.play(Create(rb), Create(cb), Create(ob), run_time=0.5)
        eq = VGroup()
        for k in range(N):
            eq.add(T(str(A_VALS[0][k]), 30, A_COLOR), T("·", 30, CHALK), T(str(B_VALS[k][0]), 30, B_COLOR))
            if k < N - 1:
                eq.add(T("+", 30, CHALK))
        eq.add(T("=", 30, CHALK), T(str(C_VALS[0][0]), 30, C_COLOR))
        eq.arrange(RIGHT, buff=0.18).move_to(DOWN * 2.45)
        self.play(*[TransformFromCopy(a(0, k), eq[4 * k]) for k in range(N)],
                  *[TransformFromCopy(b(k, 0), eq[4 * k + 2]) for k in range(N)],
                  *[FadeIn(m) for idx, m in enumerate(eq[:-1]) if idx % 4 in (1, 3) or idx == len(eq) - 2],
                  run_time=0.8)
        self.play(FadeIn(eq[-1], shift=LEFT * 0.2), run_time=0.3)
        self.play(TransformFromCopy(eq[-1], c(0, 0)), run_time=0.6)
        self.stage()

        # the rest, fast
        self.play(FadeOut(eq), run_time=0.3)
        for i in range(N):
            for j in range(N):
                if i == 0 and j == 0:
                    continue
                self.play(Transform(rb, row_box(i)), Transform(cb, col_box(j)), Transform(ob, out_box(i, j)),
                          FadeIn(c(i, j)), run_time=0.1)
        self.play(FadeOut(VGroup(rb, cb, ob)), run_time=0.3)
        note = T("Every entry of C is a row of A times a column of B: lots of small multiply-adds.", 24, CHALK,
                 t2c={"multiply-adds": GOLD})
        note.move_to(DOWN * 2.45)
        self.play(FadeIn(note, shift=UP * 0.1), run_time=0.5)
        self.stage()
        self.play(FadeOut(VGroup(A, B, C, times, equals, names, note)), run_time=0.4)

    # =====================================================================
    # 2. where it shows up
    # =====================================================================
    def everywhere(self):
        self.retitle("Where it shows up")

        items = [
            ("Neural networks", "every layer is one big\nmatrix multiply", BLUE, self.icon_nn),
            ("Graphics", "every 3D point is moved\nby a 4 × 4 matrix", GREEN, self.icon_cube),
            ("Cryptography", "post-quantum (lattice)\nschemes run on matrix math", PURPLE, self.icon_lock),
            ("Data processing", "image filters, signals,\nscientific simulations", TEAL, self.icon_bars),
        ]
        cols = VGroup()
        for (name, sub, col, icon), x in zip(items, [-5.25, -1.75, 1.75, 5.25]):
            ic = icon(col).move_to([x, 0.75, 0])
            nm = T(name, 26, CHALK).move_to([x, -0.45, 0])
            s = T(sub, 16, DIM, line_spacing=0.8)
            s.next_to(nm, DOWN, buff=0.3)
            cols.add(VGroup(ic, nm, s))

        self.play(LaggedStart(*[FadeIn(g, shift=UP * 0.2) for g in cols], lag_ratio=0.15), run_time=1.0)
        self.stage()
        self.play(FadeOut(cols), run_time=0.4)

    # ---------- icons, each about 1.3 units across ----------
    def icon_nn(self, col):
        layers = [3, 4, 2]
        dots_by_layer = VGroup()
        for li, n in enumerate(layers):
            d = VGroup(*[Dot(radius=0.07, color=col) for _ in range(n)]).arrange(DOWN, buff=0.22)
            d.move_to([(li - 1) * 0.62, 0, 0])
            dots_by_layer.add(d)
        edges = VGroup()
        for l in range(len(layers) - 1):
            for d1 in dots_by_layer[l]:
                for d2 in dots_by_layer[l + 1]:
                    edges.add(Line(d1.get_center(), d2.get_center(), stroke_width=1, color=col,
                                   stroke_opacity=0.5))
        return VGroup(edges, dots_by_layer)

    def icon_cube(self, col):
        s = 0.8
        f = Square(s, stroke_color=col, stroke_width=2).shift([-0.18, -0.18, 0])
        b = Square(s, stroke_color=col, stroke_width=2, stroke_opacity=0.5).shift([0.18, 0.18, 0])
        links = VGroup(*[Line(f.get_corner(d), b.get_corner(d), stroke_width=2, color=col, stroke_opacity=0.5)
                         for d in (UL, UR, DL, DR)])
        return VGroup(b, links, f)

    def icon_lock(self, col):
        body = RoundedRectangle(corner_radius=0.1, width=0.95, height=0.72, stroke_color=col,
                                stroke_width=2).shift(DOWN * 0.22)
        arc = Arc(radius=0.3, start_angle=0, angle=PI, stroke_color=col, stroke_width=2).shift(UP * 0.35)
        legs = VGroup(Line([-0.3, 0.35, 0], [-0.3, 0.14, 0]), Line([0.3, 0.35, 0], [0.3, 0.14, 0]))
        legs.set_stroke(col, 2)
        hole = VGroup(Dot([0, -0.16, 0], radius=0.07, color=col),
                      Line([0, -0.16, 0], [0, -0.36, 0], stroke_width=3, color=col))
        return VGroup(arc, legs, body, hole)

    def icon_bars(self, col):
        xs = np.linspace(-0.65, 0.65, 60)
        wave = VMobject(stroke_color=col, stroke_width=2.5).set_points_smoothly(
            [[x, 0.35 * np.sin(7 * x) * np.exp(-1.2 * x * x) + 0.12 * np.sin(23 * x), 0] for x in xs])
        axis = Line([-0.7, -0.5, 0], [0.7, -0.5, 0], stroke_width=1.5, color=DIM)
        return VGroup(axis, wave)

    # =====================================================================
    # 3-4. what we built, then one job: LOAD -> COMPUTE -> READBACK
    # =====================================================================
    def system(self):
        self.retitle("What we built")

        # ---------- PC ----------
        screen = RoundedRectangle(corner_radius=0.1, width=2.5, height=1.65, color=CHALK, stroke_width=2)
        screen.move_to([-5.1, -0.05, 0])
        base = Polygon([-1.4, 0, 0], [1.4, 0, 0], [1.6, -0.16, 0], [-1.6, -0.16, 0],
                       color=CHALK, stroke_width=2)
        base.next_to(screen, DOWN, buff=0.06)
        pc_lbl = T("PC  (Python)", 22, CHALK).next_to(base, DOWN, buff=0.25)
        scr_A = grid_square(4, 0.55, color=A_COLOR, stroke=2).set_fill(A_COLOR, 0.0)
        scr_B = grid_square(4, 0.55, color=B_COLOR, stroke=2)
        scr_A[0].set_fill(A_COLOR, 0.35)
        scr_B[0].set_fill(B_COLOR, 0.35)
        VGroup(scr_A, scr_B).arrange(RIGHT, buff=0.4).move_to(screen)
        pc = VGroup(screen, base, pc_lbl, scr_A, scr_B)

        # ---------- board ----------
        board = RoundedRectangle(corner_radius=0.2, width=7.5, height=4.6, color=CHALK, stroke_width=2)
        board.move_to([2.75, -0.45, 0])
        board_lbl = T("FPGA board  (DE2-115, 50 MHz)", 22, CHALK)
        board_lbl.next_to(board, UP, buff=0.15).align_to(board, LEFT)

        bus_y = -0.5
        uart = VGroup(RoundedRectangle(corner_radius=0.1, width=1.1, height=0.7, color=DIM, stroke_width=2),
                      T("UART", 18, CHALK))
        uart.move_to([-0.2, bus_y, 0])
        uart[1].move_to(uart[0])

        mem_x = 1.55
        mys = [0.6, -0.5, -1.6]
        mem_lbl = T("memory", 18, DIM).move_to([mem_x, 1.3, 0])
        mems = VGroup()
        for name, col, y in zip("ABC", (A_COLOR, B_COLOR, C_COLOR), mys):
            g = grid_square(4, 0.72, color=col, stroke=2).move_to([mem_x, y, 0])
            lab = T(name, 22, col).next_to(g, LEFT, buff=0.15)
            mems.add(VGroup(g, lab))

        arr = cell_grid(8, 8, 0.3, BLUE, stroke=1.5, fill_opacity=0.08).move_to([4.6, -0.05, 0])
        arr_lbl = T("8×8 systolic array", 20, BLUE).next_to(arr, UP, buff=0.18)
        ctr_box = RoundedRectangle(corner_radius=0.1, width=2.4, height=0.48, color=DIM, stroke_width=2)
        ctr_box.move_to([4.6, -1.85, 0])
        ctr_lbl = T("cycle counter", 18, DIM).move_to(ctr_box)
        ctr = VGroup(ctr_box, ctr_lbl)

        # wires, also the paths the bytes travel along
        cable = Line([screen.get_right()[0], bus_y, 0], [uart.get_left()[0], bus_y, 0], color=CHALK,
                     stroke_width=3)
        cable_lbl = T("UART", 20, CHALK).next_to(cable, UP, buff=0.12)
        baud_lbl = T("115,200 baud", 16, DIM).next_to(cable, DOWN, buff=0.12)
        ux = uart.get_right()[0]
        mleft = mems[0][1].get_left()[0] - 0.08
        mright = mems[0][0].get_right()[0] + 0.05
        bus_x = 0.62
        p_to_A = [[ux, bus_y, 0], [bus_x, bus_y, 0], [bus_x, mys[0], 0], [mleft, mys[0], 0]]
        p_to_B = [[ux, bus_y, 0], [mleft, mys[1], 0]]
        p_from_C = [[mleft, mys[2], 0], [bus_x, mys[2], 0], [bus_x, bus_y, 0], [ux, bus_y, 0]]
        ax = arr.get_left()[0] - 0.05
        p_A_arr = [[mright, mys[0], 0], [ax, mys[0], 0]]
        p_B_arr = [[mright, mys[1], 0], [2.7, mys[1], 0], [2.7, -0.3, 0], [ax, -0.3, 0]]
        p_arr_C = [[ax, -0.95, 0], [2.9, -0.95, 0], [2.9, mys[2], 0], [mright, mys[2], 0]]
        wires = VGroup(*[VMobject(stroke_color=DIM, stroke_width=1.5).set_points_as_corners(p)
                         for p in (p_to_A, p_to_B, p_from_C, p_A_arr, p_B_arr, p_arr_C)])

        # ---------- slide 3: the setup ----------
        self.play(Create(screen), Create(base), FadeIn(pc_lbl), FadeIn(scr_A), FadeIn(scr_B), run_time=0.7)
        self.play(Create(cable), FadeIn(cable_lbl), FadeIn(baud_lbl), Create(board), FadeIn(board_lbl),
                  Create(uart[0]), FadeIn(uart[1]), run_time=0.8)
        self.play(FadeIn(mem_lbl), FadeIn(mems), Create(wires),
                  LaggedStart(*[Create(s) for s in arr], lag_ratio=0.006), FadeIn(arr_lbl),
                  Create(ctr_box), FadeIn(ctr_lbl), run_time=1.0)

        specs = T("8-bit inputs, 32-bit results   ·   matrices up to 256 × 256, cut into 8 × 8 tiles", 20, DIM)
        specs.move_to(DOWN * 3.3)
        self.play(FadeIn(specs, shift=UP * 0.1), run_time=0.4)

        # stage strip, top right
        names = ["LOAD", "COMPUTE", "READBACK"]
        strip = VGroup()
        for i, nm in enumerate(names):
            strip.add(T(nm, 22, DIM))
            if i < 2:
                strip.add(T("→", 22, DIM))
        strip.arrange(RIGHT, buff=0.25)
        strip.shift(RIGHT * (6.6 - strip.get_right()[0])).match_y(self.title)
        self.play(FadeIn(strip), run_time=0.4)
        self.stage()

        def light(i):
            return [strip[2 * k].animate.set_color(GOLD if k == i else DIM) for k in range(3)]

        def caption(body, word, col):
            return T(body, 22, CHALK, t2c={word: col}).move_to(DOWN * 3.3)

        def stream(paths, n, col, run_time=2.0, size=0.11):
            """n small squares travel along the joined paths, one after another."""
            pts = []
            for p in paths:
                pts += p if not pts else p[1:]
            route = VMobject().set_points_as_corners(pts)
            toks = [Square(size, stroke_width=0).set_fill(col, 1).move_to(pts[0]) for _ in range(n)]
            return LaggedStart(*[Succession(FadeIn(t, run_time=0.02),
                                            MoveAlongPath(t, route, run_time=0.9, rate_func=linear),
                                            FadeOut(t, run_time=0.05)) for t in toks],
                               lag_ratio=0.1, run_time=run_time)

        cable_path = [[screen.get_right()[0], bus_y, 0], [uart.get_left()[0], bus_y, 0], [ux, bus_y, 0]]

        # ---------- slide 4: one job, LOAD -> COMPUTE -> READBACK, no pauses ----------
        cap = caption("LOAD:  Python sends A and B over UART, one byte at a time.", "LOAD:", GOLD)
        self.play(*light(0), FadeOut(specs), FadeIn(cap), run_time=0.4)
        self.play(stream([cable_path, p_to_A], 10, A_COLOR, run_time=1.6),
                  stream([cable_path, p_to_B], 10, B_COLOR, run_time=1.6),
                  Succession(Wait(0.9), AnimationGroup(mems[0][0][0].animate(run_time=0.7).set_fill(A_COLOR, 0.35),
                                                       mems[1][0][0].animate(run_time=0.7).set_fill(B_COLOR, 0.35))))
        cap2 = caption("COMPUTE:  The array works through the matrices tile by tile, and a counter times it.",
                       "COMPUTE:", GOLD)
        track = Line(ctr_box.get_left(), ctr_box.get_right(), stroke_width=3, color=FAINT)
        track.next_to(ctr_box, DOWN, buff=0.15)
        prog = Line(track.get_start(), track.get_start() + RIGHT * 0.001, stroke_width=3, color=GOLD)
        self.play(*light(1), FadeOut(cap), FadeIn(cap2), FadeIn(track),
                  ctr_box.animate.set_color(GOLD), ctr_lbl.animate.set_color(GOLD), run_time=0.4)
        self.add(prog)
        for w in range(2):
            target = Line(track.get_start(), track.get_start() + RIGHT * track.get_length() * (w + 1) / 2,
                          stroke_width=3, color=GOLD)
            anims = []
            for idx, sq in enumerate(arr):
                r, c = divmod(idx, 8)
                anims.append(Succession(Wait(0.3 + (r + c) * 0.045),
                                        sq.animate(run_time=0.15).set_fill(BLUE, 0.85),
                                        sq.animate(run_time=0.35).set_fill(BLUE, 0.08)))
            self.play(stream([p_A_arr], 6, A_COLOR, run_time=1.2, size=0.09),
                      stream([p_B_arr], 6, B_COLOR, run_time=1.2, size=0.09),
                      AnimationGroup(*anims), Transform(prog, target, rate_func=linear), run_time=1.6)
            self.play(stream([p_arr_C], 5, C_COLOR, run_time=0.6, size=0.09),
                      mems[2][0][0].animate.set_fill(C_COLOR, 0.18 * (w + 1)), run_time=0.6)
        self.play(ctr_box.animate.set_color(DIM), ctr_lbl.animate.set_color(DIM), run_time=0.2)

        cap3 = caption("READBACK:  C and the cycle count stream back to Python.", "READBACK:", GOLD)
        back_path = [[ux, bus_y, 0], [uart.get_left()[0], bus_y, 0], [screen.get_right()[0], bus_y, 0]]
        self.play(*light(2), FadeOut(cap2), FadeIn(cap3), FadeOut(VGroup(track, prog)), run_time=0.4)
        self.play(stream([p_from_C, back_path], 10, C_COLOR, run_time=1.6),
                  Succession(Wait(0.8), mems[2][0][0].animate(run_time=0.8).set_fill(C_COLOR, 0.0)))
        ctr_path = [[ctr_box.get_left()[0], ctr_box.get_y(), 0], [2.9, ctr_box.get_y(), 0], [2.9, mys[2], 0],
                    [bus_x, mys[2], 0], [bus_x, bus_y, 0], [ux, bus_y, 0], [screen.get_right()[0], bus_y, 0]]
        self.play(stream([ctr_path], 3, GOLD, run_time=1.2, size=0.13))

        scr_C = grid_square(4, 0.55, color=C_COLOR, stroke=2)
        scr_C[0].set_fill(C_COLOR, 0.35)
        cyc = T("cycles", 18, GOLD)
        VGroup(scr_C, cyc).arrange(RIGHT, buff=0.3).move_to(screen)
        self.play(FadeOut(VGroup(scr_A, scr_B), shift=UP * 0.15), FadeIn(scr_C, shift=UP * 0.15),
                  FadeIn(cyc, shift=UP * 0.15), run_time=0.5)
        self.stage(0.6)
