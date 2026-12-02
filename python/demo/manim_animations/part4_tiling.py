"""
Part 4a: Inside COMPUTE, cutting the matrices into tiles.
The array only multiplies 8x8 blocks, so A and B are padded with zeros to
whole tiles and cut up. Each output tile of C is built by walking along
A's tile row and B's tile column, one tile step at a time.

Toy example (no measured numbers): A is 16 x 24, B is 24 x 13 (padded to 16).

Render:  manim -pql part4_tiling.py Tiling
"""

from common import *

TILE = 0.9  # size of one 8x8 tile on screen


class Tiling(StageScene):
    def construct(self):
        title = self.header("Inside COMPUTE: tiles")

        # tile counts for the toy example
        tm, tn, tq = 2, 3, 2

        # ---------- the array only takes 8x8 ----------
        arr = cell_grid(8, 8, 0.22, BLUE, stroke=1.5, fill_opacity=0.15).move_to([3.9, 1.85, 0])
        arr_label = T("our array:\n8×8 at a time", 22, LIGHT_BLUE, line_spacing=0.8).next_to(arr, DOWN, buff=0.2)

        # ---------- matrices laid out like a multiplication: B on top, A on the left, C in the corner ----------
        origin_c = np.array([-0.9, -2.0, 0])  # center of C
        C = self.tiled(tm, tq, CHALK).move_to(origin_c)
        A = self.tiled(tm, tn, CHALK).next_to(C, LEFT, buff=0.5)
        B = self.tiled(tn, tq, CHALK).next_to(C, UP, buff=0.5)
        la = T("A", 30).next_to(A, LEFT, buff=0.2)
        lb = T("B", 30).next_to(B, LEFT, buff=0.2)
        lc = T("C = A × B", 26).next_to(C, DOWN, buff=0.2)
        dim_a = T("16 × 24", 18, DIM).next_to(A, DOWN, buff=0.15)
        dim_b = T("24 × 13", 18, DIM).next_to(B, UP, buff=0.12)

        # padding on B (and C): real data is 13 columns wide, padded to 16
        pad_w = TILE * 3 / 8
        pad_b = Rectangle(width=pad_w, height=B.height, stroke_width=0).set_fill(DIM, 0.55)
        pad_b.align_to(B, RIGHT).align_to(B, UP)
        pad_c = Rectangle(width=pad_w, height=C.height, stroke_width=0).set_fill(DIM, 0.55)
        pad_c.align_to(C, RIGHT).align_to(C, UP)
        pad_note = T("13 → 16:\nzeros added so\nevery side fits 8s", 18, DIM, line_spacing=0.8).next_to(B, RIGHT, buff=0.3)

        self.play(Write(title), run_time=0.8)
        self.play(Create(arr), FadeIn(arr_label))
        self.play(*[Create(m[0]) for m in (A, B, C)], FadeIn(la), FadeIn(lb), FadeIn(lc), run_time=1.2)
        self.stage()

        # pad, then cut into tiles
        self.play(FadeIn(dim_a), FadeIn(dim_b))
        self.play(FadeIn(pad_b), FadeIn(pad_c), FadeIn(pad_note))
        self.play(*[Create(m[1]) for m in (A, B, C)], run_time=1.0)
        self.stage()

        # ---------- build output tile C[0,0] one tile step at a time ----------
        step_count = 0
        counter = T("tile steps: 0", 26, GOLD).move_to([3.9, -0.35, 0])
        self.play(FadeIn(counter))

        progress = {}
        for i in range(tm):
            for j in range(tq):
                fast = (i, j) != (0, 0)
                rt = 0.25 if fast else 0.7
                c_tile = self.tile_rect(C, tm, tq, i, j, GOLD)
                fill = self.tile_rect(C, tm, tq, i, j, BLUE).set_stroke(width=0).set_fill(BLUE, 0)
                self.add(fill)
                self.play(Create(c_tile), run_time=rt)
                for k in range(tn):
                    a_t = self.tile_rect(A, tm, tn, i, k, GOLD).set_fill(GOLD, 0.25)
                    b_t = self.tile_rect(B, tn, tq, k, j, GOLD).set_fill(GOLD, 0.25)
                    step_count += 1
                    new_counter = T(f"tile steps: {step_count}", 26, GOLD).move_to(counter, aligned_edge=LEFT)
                    if not fast:
                        a_copy = a_t.copy()
                        b_copy = b_t.copy()
                        self.play(FadeIn(a_t), FadeIn(b_t), run_time=0.4)
                        self.play(a_copy.animate.move_to(arr).scale(0.6),
                                  b_copy.animate.move_to(arr).scale(0.6), run_time=0.6)
                        self.play(arr.animate.set_fill(BLUE, 0.7), FadeOut(a_copy), FadeOut(b_copy),
                                  fill.animate.set_fill(BLUE, 0.6 * (k + 1) / tn),
                                  Transform(counter, new_counter), run_time=0.4)
                        self.play(arr.animate.set_fill(BLUE, 0.15), FadeOut(a_t), FadeOut(b_t), run_time=0.3)
                    else:
                        self.play(FadeIn(a_t), FadeIn(b_t), arr.animate.set_fill(BLUE, 0.7),
                                  fill.animate.set_fill(BLUE, 0.6 * (k + 1) / tn),
                                  Transform(counter, new_counter), run_time=rt)
                        self.play(FadeOut(a_t), FadeOut(b_t), arr.animate.set_fill(BLUE, 0.15), run_time=rt * 0.6)
                self.play(FadeOut(c_tile), run_time=rt * 0.6)
                if (i, j) == (0, 0):
                    note = T("one output tile =\nwalk A's row × B's column", 20, CHALK, line_spacing=0.8)
                    note.next_to(counter, DOWN, buff=0.35)
                    self.play(FadeIn(note))
                    self.stage()
                    self.play(FadeOut(note))
        self.stage()

        # ---------- the rule ----------
        shape = T("A is m × n,  B is n × q", 20, DIM)
        rule = T("tile steps = tiles(m) × tiles(n) × tiles(q)", 20, CHALK)
        toy = T(f"here:  {tm} × {tn} × {tq} = {tm * tn * tq}", 20, GOLD)
        layer1 = T("layer 1 (8 × 256 by 256 × 16):\n1 × 32 × 2 = 64", 20, LIGHT_BLUE, line_spacing=0.8)
        rules = VGroup(shape, rule, toy, layer1).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        rules.move_to([3.85, -1.45, 0])
        box = SurroundingRectangle(rules, color=DIM, buff=0.25, corner_radius=0.1).set_fill(BG, 0.95)
        self.play(FadeOut(counter), FadeIn(box), FadeIn(rules[0]), FadeIn(rules[1]))
        self.play(FadeIn(rules[2]))
        self.play(FadeIn(rules[3]))
        self.stage(1.0)

    # ---------- helpers ----------
    def tiled(self, rows, cols, color):
        """Outline of a rows x cols tile matrix: [0] = border, [1] = tile lines."""
        w, h = cols * TILE, rows * TILE
        border = Rectangle(width=w, height=h, color=color, stroke_width=2.5)
        lines = VGroup()
        for c in range(1, cols):
            x = -w / 2 + c * TILE
            lines.add(Line([x, -h / 2, 0], [x, h / 2, 0], color=color, stroke_width=1.5))
        for r in range(1, rows):
            y = h / 2 - r * TILE
            lines.add(Line([-w / 2, y, 0], [w / 2, y, 0], color=color, stroke_width=1.5))
        return VGroup(border, lines)

    def tile_rect(self, mat, rows, cols, r, c, color):
        tl = mat[0].get_corner(UL)
        sq = Square(TILE, color=color, stroke_width=4)
        sq.move_to(tl + np.array([(c + 0.5) * TILE, -(r + 0.5) * TILE, 0]))
        return sq
