"""
Part 4: The tiling controller (Eitan's part). Comes right after Barry's part 3.

Slides (one click each with manim-slides). Section, then what's on screen:

  KEEPING THE ARRAY BUSY
   1. one tile at a time (36% busy) vs tiles back to back

  TILES
   2. A, B and C cut into 8 x 8 tiles (zero padding at the edges)
   3. the first C tile: a row of A tiles times a column of B tiles
   4. the rest of the C tiles: 3 tile multiplies each, 12 in total
   5. the formula behind it, and the ceil(n/8) trick with no divider

  THE FLAG WAVE
   6. the flag rides in with the first values of a new tile
   7. back to back: the flag is the only line between two tiles

  CATCHING THE EXIT FLAG
   8. the flag leaves at cell (7,7): exit_flag, the writer copies one row per cycle
   9. one flag behind: the first exit_flag has nothing behind it, FLUSH pushes out the last

  THE FEEDER AND THE WRITER
  10. the two full diagrams (diagrams/addr_controller/*_nov13.drawio.png)

  COMPUTE, ALL TOGETHER
  11. addr_controller, memory and the array, and the wires between them
  12. run: the array fills, then C tile 0 is saved while tiles 1 and 2 stream in
  13. run to the end: all four C tiles saved, wdone

  HAND-OFF
  14. back to the busy chart, then UART

The simulation follows the RTL timing (rtl/addr_controller, rtl/systolic_array):
  - cell (r, c) holds stream element x = t - r - c
  - a flag rides with the first element of every output tile (x % L == 0, L = tiles_n * 8)
  - FLUSH sends one more output tile's worth of cycles, so one more flag
  - exit_flag = flag_wire[7][7], so it is high one cycle after the flag passes cell (7, 7)
  - writer: IDLE -exit_flag-> WAIT -exit_flag-> ROW_COPY (rows 0..7, one per cycle) -> WAIT ...
It leaves out the one-cycle memory read delay, so cycle numbers are the model's, not a waveform's.

Example job: A is 16 x 24, B is 24 x 16 (tiles_m = 2, tiles_n = 3, tiles_q = 2).

Render:  manim -pql part4_tiling_controller.py TilingController
Slides:  SLIDES=1 manim -qh part4_tiling_controller.py TilingController
"""

import math

from common import *

A_COLOR = LIGHT_BLUE
B_COLOR = GREEN
C_COLOR = GOLD
FLAG = GOLD
TEAL = "#5CD0B3"
ORANGE = "#F0AC5F"
MAROON = "#C55F73"

# one color per output tile of C, in the order the feeder walks them (i outer, j inner)
TILE_COLORS = [BLUE, ORANGE, MAROON, TEAL]

DIAGRAMS = Path(__file__).resolve().parents[3] / "diagrams" / "addr_controller"

# ---------------------------------------------------------------------------
# the example job, and the timing model
# ---------------------------------------------------------------------------
AS = 8
TM, TN, TQ = 2, 3, 2          # tiles of m, n, q
L = TN * AS                   # cycles between flags (one output tile)
P = TM * TQ                   # output tiles
REAL = P * L                  # stream elements carrying real data
S = REAL + L                  # plus FLUSH: one more output tile's worth
EXITS = [2 * (AS - 1) + 1 + o * L for o in range(P + 1)]  # cycles exit_flag is high
T_END = EXITS[-1] + AS + 1   # writer in DONE (wdone)


def elem(t, r, c):
    return t - r - c


def copy_at(t):
    """(tile, row) the writer copies on cycle t, or None."""
    for o in range(1, P + 1):
        if EXITS[o] + 1 <= t <= EXITS[o] + AS:
            return o - 1, t - EXITS[o] - 1
    return None


def writer_state(t):
    if t <= EXITS[0]:
        return "IDLE"
    if copy_at(t):
        return "ROW_COPY"
    if t <= EXITS[-1]:
        return "WAIT"
    if t == EXITS[-1] + AS + 1:
        return "DONE"
    return "IDLE"


def feeder_text(t):
    if t < 0:
        return "feeder: IDLE"
    if t < REAL:
        o = t // L
        return f"feeder: C tile ({o // TQ}, {o % TQ}),  k = {(t % L) // AS}"
    if t < S:
        return "feeder: FLUSH"
    return "feeder: DONE"


def writer_text(t):
    st = writer_state(t)
    if st == "ROW_COPY":
        o, r = copy_at(t)
        return f"writer: ROW_COPY,  row {r} of C tile ({o // TQ}, {o % TQ})"
    if st == "DONE":
        return "writer: DONE  (wdone)"
    return f"writer: {st}"


def busy(t):
    return sum(1 for r in range(AS) for c in range(AS) if 0 <= elem(t, r, c) < REAL)


# ---------------------------------------------------------------------------
# small drawing helpers
# ---------------------------------------------------------------------------
def tiled(rows, cols, tile, color=CHALK):
    """rows x cols tiles: VGroup(outline, inner lines, tiles[r * cols + c])."""
    w, h = cols * tile, rows * tile
    outline = Rectangle(width=w, height=h, color=color, stroke_width=2.5)
    lines = VGroup()
    for k in range(1, cols):
        x = -w / 2 + k * tile
        lines.add(Line([x, -h / 2, 0], [x, h / 2, 0], stroke_width=1.5, color=DIM))
    for k in range(1, rows):
        y = h / 2 - k * tile
        lines.add(Line([-w / 2, y, 0], [w / 2, y, 0], stroke_width=1.5, color=DIM))
    tiles = VGroup()
    for r in range(rows):
        for c in range(cols):
            s = Square(tile, stroke_width=0).set_fill(color, 0)
            s.move_to([-w / 2 + (c + 0.5) * tile, h / 2 - (r + 0.5) * tile, 0])
            tiles.add(s)
    return VGroup(outline, lines, tiles)


def wire(points, label=None, label_pos=None, size=17):
    """An L-shaped wire with an arrow head on the last segment, plus an optional mono label."""
    pts = [np.array(p, dtype=float) for p in points]
    body = VMobject(stroke_width=2.5, stroke_color=DIM)
    corners = pts[:-1] if len(pts) > 2 else [pts[0], pts[0] + 1e-3 * (pts[1] - pts[0])]
    body.set_points_as_corners(corners)
    tip = Arrow(pts[-2], pts[-1], buff=0, stroke_width=2.5, color=DIM,
                max_tip_length_to_length_ratio=0.5, tip_length=0.16)
    g = VGroup(body, tip)
    if label:
        lbl = Text(label, font=MONO, font_size=size, color=DIM).move_to(label_pos)
        g.add(lbl)
    return g


def light(w, on, color):
    """Bright when the wire carries something this cycle."""
    col = color if on else DIM
    width = 5 if on else 2.5
    w[0].set_stroke(col, width, opacity=1 if on else 0.7)
    w[1].set_color(col).set_stroke(width=width)
    w[1].set_opacity(1 if on else 0.7)
    if len(w) > 2:
        w[2].set_color(color if on else DIM)


def diagram(name, max_px=2200):
    """A draw.io export as an image (converted to RGBA so manim can show it)."""
    from PIL import Image
    im = Image.open(DIAGRAMS / name).convert("RGBA")
    im.thumbnail((max_px, max_px))
    return ImageMobject(np.array(im))


_fonts = set(manimpango.list_fonts())
MONO = next((f for f in ("Menlo", "SF Mono", "DejaVu Sans Mono") if f in _fonts), "Monospace")


class Readout(VGroup):
    """A line of text that changes with the cycle. Text objects are cached, so updates are cheap."""

    def __init__(self, fn, anchor, size=20, color=CHALK, mono=False):
        super().__init__()
        self.fn, self.anchor, self.size, self.color, self.mono = fn, np.array(anchor), size, color, mono
        self.cache, self.cur = {}, None
        self.show(0)

    def show(self, t):
        s = self.fn(t)
        if s == self.cur:
            return
        if s not in self.cache:
            if self.mono:
                m = Text(s, font=MONO, font_size=self.size, color=self.color)
            else:
                m = T(s, self.size, self.color)
            self.cache[s] = m.move_to(self.anchor, aligned_edge=LEFT)
        self.submobjects = [self.cache[s]]
        self.cur = s


# ---------------------------------------------------------------------------
# the array, driven by a cycle counter
# ---------------------------------------------------------------------------
class ArrayView(VGroup):
    """
    The 8 x 8 array with A values coming in from the left (flag riding along) and B values from the top.
    Cell fill = which C tile its running_sum belongs to. A gold cell = the flag is in it this cycle.
    Call update(t) with a (possibly fractional) cycle; values glide between cells.
    """

    def __init__(self, side, gap, center, queue=2, tokens=True):
        super().__init__()
        self.side, self.pitch, self.queue = side, side + gap, queue
        self.cells = cell_grid(AS, AS, side, BLUE, stroke=2, gap=gap, fill_opacity=0.05).move_to(center)
        self.x0, self.y0 = self.cells[0].get_center()[:2]
        self.add(self.cells)
        n_pool = AS + queue + 1
        tok = side * 0.24
        self.a_tok = [[Square(tok, stroke_width=0) for _ in range(n_pool)] for _ in range(AS)]
        self.b_tok = [[Square(tok, stroke_width=0) for _ in range(n_pool)] for _ in range(AS)]
        self.tokens = VGroup(*[s for row in self.a_tok for s in row], *[s for col in self.b_tok for s in col])
        if tokens:
            self.add(self.tokens)
        self.row_box = Rectangle(width=AS * self.pitch, height=self.pitch, color=CHALK, stroke_width=4)
        self.row_box.set_stroke(opacity=0)
        self.add(self.row_box)
        self.update_t(-3)

    def cx(self, c):
        return self.x0 + c * self.pitch

    def cy(self, r):
        return self.y0 - r * self.pitch

    def _fade(self, p):
        """Opacity of a value at (fractional) position p along its row or column."""
        q = self.queue
        if p < -q or p > AS - 0.5:
            return 0.0
        return min(1.0, p + q, (AS - 0.5 - p) / 0.5)

    def update_t(self, t):
        n = math.floor(t)
        frac = t - n
        for idx, sq in enumerate(self.cells):
            r, c = divmod(idx, AS)
            x = elem(n, r, c)
            if 0 <= x < REAL:
                sq.set_fill(TILE_COLORS[x // L], 0.55)
            elif REAL <= x < S:
                sq.set_fill(DIM, 0.22)
            else:
                sq.set_fill(BLUE, 0.05)
            if 0 <= x < S and x % L == 0:
                sq.set_stroke(FLAG, 5)
            else:
                sq.set_stroke(BLUE, 2)
        off = self.side * 0.2
        big = self.side * 0.36
        small = self.side * 0.24
        for r in range(AS):
            for idx, sq in enumerate(self.a_tok[r]):
                ci = idx - self.queue - 1
                p = ci + frac
                x = n - r - ci
                op = self._fade(p) if 0 <= x < S else 0.0
                flag = 0 <= x < S and x % L == 0
                col = FLAG if flag else (DIM if x >= REAL else A_COLOR)
                sq.set_fill(col, op)
                sq.stretch_to_fit_width(big if flag else small).stretch_to_fit_height(big if flag else small)
                sq.move_to([self.cx(p), self.cy(r) - off, 0])
        for c in range(AS):
            for idx, sq in enumerate(self.b_tok[c]):
                ri = idx - self.queue - 1
                p = ri + frac
                x = n - c - ri
                op = self._fade(p) if 0 <= x < S else 0.0
                sq.set_fill(DIM if x >= REAL else B_COLOR, op)
                sq.move_to([self.cx(c) + off, self.cy(p), 0])
        cp = copy_at(n)
        if cp:
            self.row_box.move_to([self.cx((AS - 1) / 2), self.cy(cp[1]), 0]).set_stroke(opacity=1)
        else:
            self.row_box.set_stroke(opacity=0)


class CMemory(VGroup):
    """C in memory: TM x TQ tiles, each cut into 8 row strips that fill in as the writer copies them."""

    def __init__(self, tile, center, outline=CHALK):
        super().__init__()
        self.grid = tiled(TM, TQ, tile, outline).move_to(center)
        self.strips = {}
        for o in range(P):
            i, j = divmod(o, TQ)
            t_sq = self.grid[2][i * TQ + j]
            for r in range(AS):
                s = Rectangle(width=tile * 0.92, height=tile / AS * 0.8, stroke_width=0)
                s.move_to(t_sq.get_top() + DOWN * tile / AS * (r + 0.5)).set_fill(TILE_COLORS[o], 0)
                self.strips[(o, r)] = s
        self.add(self.grid, *self.strips.values())

    def update_t(self, t):
        n = math.floor(t)
        for (o, r), s in self.strips.items():
            done = EXITS[o + 1] + 1 + r <= n
            s.set_fill(opacity=0.85 if done else 0)


# ---------------------------------------------------------------------------
# the scene
# ---------------------------------------------------------------------------
class TilingController(StageScene):
    skip_reversing = True

    def construct(self):
        self.title = self.header("Keeping the array busy")
        self.play(Write(self.title), run_time=0.6)
        self.hook()
        self.tiles()
        self.flag_wave()
        self.exit_flag()
        self.diagrams()
        self.compute()
        self.hand_off()

    def retitle(self, text):
        new = self.header(text)
        self.play(FadeTransform(self.title, new), run_time=0.7)
        self.title = new

    def clear_stage(self, run_time=0.5):
        rest = [m for m in self.mobjects if m is not self.title]
        if rest:
            self.play(*[FadeOut(m) for m in rest], run_time=run_time)
        for m in rest:
            m.clear_updaters()

    def run(self, tracker, a, b, sec_per_cycle, reads=()):
        """Step the cycle counter from a to b, one play per cycle.
        Readouts change between plays (manim draws a fixed list of mobjects during a play,
        so swapping text inside one would leave the old text on screen)."""
        for n in range(a, b):
            for r in reads:
                r.show(n)
            tracker.set_value(n)
            self.play(tracker.animate.set_value(n + 1), run_time=sec_per_cycle, rate_func=linear)
        for r in reads:
            r.show(b)

    # =====================================================================
    # 1. KEEPING THE ARRAY BUSY
    # =====================================================================
    def hook(self):
        u = 0.115  # width of one cycle
        x0 = -2.8
        drain = 2 * (AS - 1)

        def block(start, length, y, color, op):
            r = Rectangle(width=length * u, height=0.5, stroke_width=1.5, color=color).set_fill(color, op)
            return r.move_to([x0 + (start + length / 2) * u, y, 0])

        y1, y2 = 0.9, -1.0
        one = VGroup()
        for k in range(3):
            s = k * (AS + drain)
            one.add(block(s, AS, y1, TILE_COLORS[k], 0.7), block(s + AS, drain, y1, DIM, 0.15))
        b2b = VGroup(*[block(k * AS, AS, y2, TILE_COLORS[k], 0.7) for k in range(3)],
                     block(3 * AS, drain, y2, DIM, 0.15))
        l1 = T("one tile at a time", 24).next_to(one, LEFT, buff=0.35)
        l2 = T("tiles back to back", 24).next_to(b2b, LEFT, buff=0.35)
        l2.align_to(l1, RIGHT)
        key = VGroup(
            VGroup(VGroup(*[Square(0.2, stroke_width=0).set_fill(col, 0.7) for col in TILE_COLORS[:3]]).arrange(RIGHT, buff=0.03),
                   T("feeding a tile (8 cycles)", 18, DIM)),
            VGroup(Square(0.25, stroke_width=1.5, color=DIM).set_fill(DIM, 0.15),
                   T("draining the array (14 cycles)", 18, DIM)),
        )
        for g in key:
            g.arrange(RIGHT, buff=0.15)
        key.arrange(RIGHT, buff=0.6).move_to([0, 2.3, 0])

        avg = round(100 * AS ** 3 / ((3 * (AS - 1) + 1) * AS * AS))
        n1 = T(f"{avg}% busy on average (from part 3)", 20, RED).next_to(one, DOWN, buff=0.18).align_to(one, LEFT)
        n2 = T("the next tile follows right behind: no drain between tiles", 20, GOLD)
        n2.next_to(b2b, DOWN, buff=0.18).align_to(b2b, LEFT)
        goal = T("My part: feed the right tile at the right time, and save the answers.", 24, CHALK)
        goal.move_to([0, -3.1, 0])

        self.play(FadeIn(key), FadeIn(l1), LaggedStart(*[GrowFromEdge(b, LEFT) for b in one], lag_ratio=0.5),
                  run_time=1.4)
        self.play(FadeIn(n1, shift=UP * 0.1), run_time=0.4)
        self.play(FadeIn(l2), LaggedStart(*[GrowFromEdge(b, LEFT) for b in b2b], lag_ratio=0.5), run_time=1.0)
        self.play(FadeIn(n2, shift=UP * 0.1), FadeIn(goal), run_time=0.5)
        self.stage()
        self.clear_stage()

    # =====================================================================
    # 2-3. TILES
    # =====================================================================
    def tiles(self):
        self.retitle("Cutting the matrices into tiles")
        tile = 0.72
        C = tiled(TM, TQ, tile).move_to([-1.9, -1.75, 0])
        A = tiled(TM, TN, tile).next_to(C, LEFT, buff=0.45)
        B = tiled(TN, TQ, tile).next_to(C, UP, buff=0.45)
        la = T("A", 30, A_COLOR).next_to(A, LEFT, buff=0.2)
        lb = T("B", 30, B_COLOR).next_to(B, LEFT, buff=0.2)
        lc = T("C", 30, C_COLOR).next_to(C, RIGHT, buff=0.2)
        da = T("16 × 24", 18, DIM).next_to(A, DOWN, buff=0.15)
        db = T("24 × 16", 18, DIM).next_to(B, RIGHT, buff=0.2)
        note = T("every square is one 8 × 8 tile", 20, DIM).move_to([3.9, 1.9, 0])
        pad = T("edges padded with zeros if a side\nisn't a multiple of 8", 18, DIM, line_spacing=0.8)
        pad.next_to(note, DOWN, buff=0.3)
        self.play(*[Create(m[0]) for m in (A, B, C)], FadeIn(la), FadeIn(lb), FadeIn(lc), run_time=0.8)
        self.play(*[Create(m[1]) for m in (A, B, C)], FadeIn(da), FadeIn(db), FadeIn(note), run_time=0.6)
        self.play(FadeIn(pad, shift=UP * 0.1), run_time=0.4)
        self.stage()  # 2a. just sliced

        count = 0
        cnt = T("tile multiplies: 0", 24, GOLD).move_to([3.9, 1.2, 0])
        self.play(FadeOut(pad), FadeIn(cnt), run_time=0.3)
        for o in range(P):
            i, j = divmod(o, TQ)
            ct = C[2][i * TQ + j]
            box = SurroundingRectangle(ct, color=GOLD, buff=0, stroke_width=4)
            self.play(Create(box), run_time=0.25 if o else 0.4)
            for k in range(TN):
                at, bt = A[2][i * TN + k], B[2][k * TQ + j]
                count += 1
                rt = 0.55 if o == 0 else 0.22
                self.play(at.animate.set_fill(A_COLOR, 0.65), bt.animate.set_fill(B_COLOR, 0.65),
                          ct.animate.set_fill(TILE_COLORS[o], 0.75 * (k + 1) / TN),
                          Transform(cnt, T(f"tile multiplies: {count}", 24, GOLD).move_to(cnt)), run_time=rt)
                self.play(at.animate.set_fill(A_COLOR, 0), bt.animate.set_fill(B_COLOR, 0), run_time=rt * 0.6)
            if o == 0:
                # 2b. stop on the first C tile: its row of A tiles and column of B tiles, side by side
                row = VGroup(*[A[2][i * TN + k] for k in range(TN)])
                col = VGroup(*[B[2][k * TQ + j] for k in range(TN)])
                row_box = SurroundingRectangle(row, color=A_COLOR, buff=0, stroke_width=3)
                col_box = SurroundingRectangle(col, color=B_COLOR, buff=0, stroke_width=3)
                rule = T("one C tile = a row of A tiles\n· a column of B tiles", 20, CHALK, line_spacing=0.8)
                rule.next_to(cnt, DOWN, buff=0.3)
                self.play(Create(row_box), Create(col_box), row.animate.set_fill(A_COLOR, 0.3),
                          col.animate.set_fill(B_COLOR, 0.3), FadeIn(rule, shift=UP * 0.1), run_time=0.6)
                self.stage()
                self.play(FadeOut(row_box), FadeOut(col_box), FadeOut(rule), row.animate.set_fill(A_COLOR, 0),
                          col.animate.set_fill(B_COLOR, 0), run_time=0.4)
            self.play(FadeOut(box), run_time=0.15)
        sumup = T(f"{P} C tiles × {TN} steps each\n= {P * TN} tile multiplies", 22, CHALK, line_spacing=0.8)
        sumup.next_to(cnt, DOWN, buff=0.3)
        self.play(FadeIn(sumup, shift=UP * 0.1), run_time=0.4)
        self.stage()

        # ---------- 3. the formula ----------
        self.play(FadeOut(note), FadeOut(cnt), FadeOut(sumup), run_time=0.3)
        f = self.formula().move_to([3.5, 1.35, 0])
        each = T("C, A, B here are 8 × 8 tiles, not single numbers", 18, DIM).next_to(f, DOWN, buff=0.35)
        here = T("here n = 24, so ⌈24 / 8⌉ = 3 steps per C tile", 20, CHALK).next_to(each, DOWN, buff=0.35)
        hw_title = T("⌈n / 8⌉ in hardware, with no divider:", 20, GOLD)
        hw = Text("(n >> 3) + |n[2:0]", font=MONO, font_size=22, color=CHALK)
        hw_note = T("shift right by 3, add 1 if any of the low 3 bits are set", 17, DIM)
        hw_g = VGroup(hw_title, hw, hw_note).arrange(DOWN, buff=0.15).next_to(here, DOWN, buff=0.45)
        self.play(Write(f), run_time=1.2)
        self.play(FadeIn(each), run_time=0.4)
        self.play(FadeIn(here), run_time=0.4)
        self.play(FadeIn(hw_g, shift=UP * 0.1), run_time=0.5)
        self.stage()
        self.clear_stage()

    def formula(self):
        def sym(s, color, size=46):
            return T(s, size, color, slant=ITALIC)

        def sub(base, s, color):
            return T(s, 22, color, slant=ITALIC).next_to(base, RIGHT, buff=0.03).align_to(base, DOWN).shift(DOWN * 0.12)

        c = sym("C", C_COLOR)
        cs = sub(c, "i,j", C_COLOR)
        eq = T("=", 44)
        sig = T("Σ", 74)
        a = sym("A", A_COLOR)
        a_s = sub(a, "i,k", A_COLOR)
        b = sym("B", B_COLOR)
        b_s = sub(b, "k,j", B_COLOR)
        parts = VGroup(VGroup(c, cs), eq, sig, VGroup(a, a_s), VGroup(b, b_s)).arrange(RIGHT, buff=0.22)
        parts[4].shift(RIGHT * 0.05)
        top = T("⌈n / 8⌉ − 1", 20, t2s={"n": ITALIC}).next_to(sig, UP, buff=0.08)
        bot = T("k = 0", 20, t2s={"k": ITALIC}).next_to(sig, DOWN, buff=0.08)
        return VGroup(parts, top, bot)

    # =====================================================================
    # 4-5. THE FLAG WAVE
    # =====================================================================
    def flag_wave(self):
        self.retitle("The flag wave")
        view = ArrayView(0.56, 0.07, [-0.2, -0.45, 0], queue=2)
        t = ValueTracker(-3)
        view.add_updater(lambda m: m.update_t(t.get_value()))

        legend_c = CMemory(0.55, [4.9, 1.3, 0], outline=DIM)
        for s in legend_c.strips.values():
            s.set_fill(opacity=0)
        for o in range(P):
            legend_c.grid[2][o].set_fill(TILE_COLORS[o], 0.55)
        leg_t = T("cell color = which C tile\nits running_sum is for", 18, DIM, line_spacing=0.8)
        leg_t.next_to(legend_c, DOWN, buff=0.2)
        flag_key = VGroup(Square(0.3, color=FLAG, stroke_width=5), T("flag in this cell", 18, FLAG))
        flag_key.arrange(RIGHT, buff=0.15).next_to(leg_t, DOWN, buff=0.4)
        cyc = Readout(lambda n: f"cycle {max(n, 0)}", [3.7, -1.5, 0], 24, GOLD)
        bsy = Readout(lambda n: f"busy: {busy(n)} / 64", [3.7, -2.05, 0], 22)

        a_l = T("A + flag", 22, A_COLOR).move_to([-5.0, 1.8, 0])
        b_l = T("B", 22, B_COLOR).move_to([-3.4, 2.9, 0])
        self.play(FadeIn(view.cells), FadeIn(legend_c), FadeIn(leg_t), FadeIn(flag_key), FadeIn(a_l), FadeIn(b_l),
                  run_time=0.6)
        self.add(view, cyc, bsy)
        self.run(t, -3, 9, 0.32, [cyc, bsy])
        n1 = T("The flag rides in with the first values of a new tile:\nthat cell sends its sum to out_reg and starts over.",
               21, CHALK, line_spacing=0.8, t2c={"flag": FLAG, "out_reg": C_COLOR})
        n1.move_to([-0.2, -3.45, 0])
        self.play(FadeIn(n1), run_time=0.4)
        self.stage()

        # ---------- 5. back to back ----------
        self.play(FadeOut(n1), run_time=0.3)
        self.run(t, 9, 31, 0.22, [cyc, bsy])
        n2 = T("The next tile comes right behind. No gap, nothing to clear:\nthe flag is the only line between two tiles.",
               21, CHALK, line_spacing=0.8, t2c={"flag": FLAG})
        n2.move_to(n1)
        self.play(FadeIn(n2), run_time=0.4)
        self.stage()
        self.clear_stage()

    # =====================================================================
    # 6-7. CATCHING THE EXIT FLAG
    # =====================================================================
    def exit_flag(self):
        self.retitle("Catching the exit flag")
        view = ArrayView(0.5, 0.06, [-2.6, -0.55, 0], queue=2)
        cmem = CMemory(1.35, [3.6, -0.75, 0])
        c_lbl = T("C in memory", 22, C_COLOR).next_to(cmem, UP, buff=0.2)
        t = ValueTracker(30)
        view.add_updater(lambda m: m.update_t(t.get_value()))
        cmem.add_updater(lambda m: m.update_t(t.get_value()))

        corner = view.cells[AS * AS - 1]
        ex_dot = Dot(radius=0.11, color=FLAG).next_to(corner, RIGHT, buff=0.2)
        ex_lbl = Text("exit_flag", font=MONO, font_size=18, color=FLAG).next_to(ex_dot, RIGHT, buff=0.12)
        ex_dot.add_updater(lambda m: m.set_opacity(1 if math.floor(t.get_value()) in EXITS else 0.15))
        rows_arrow = Arrow(view.cells.get_right() + RIGHT * 0.15, cmem.get_left() + LEFT * 0.15, color=DIM,
                           stroke_width=3, buff=0)
        rows_lbl = T("one row per cycle", 18, DIM).next_to(rows_arrow, UP, buff=0.1)
        wr = Readout(lambda n: writer_text(n), [0.2, 2.35, 0], 20, CHALK)
        cyc = Readout(lambda n: f"cycle {n}", [-6.6, 2.35, 0], 22, GOLD)

        self.play(FadeIn(view.cells), FadeIn(cmem), FadeIn(c_lbl), FadeIn(ex_lbl), FadeIn(ex_dot),
                  GrowArrow(rows_arrow), FadeIn(rows_lbl), run_time=0.6)
        self.add(view, cmem, wr, cyc)
        wr.show(30)
        cyc.show(30)
        self.run(t, 30, 49, 0.3, [wr, cyc])
        note = T("The flag leaves at the last cell. Every row is finished by then, and stays\n"
                 "in out_reg until the next flag gets there, so the writer copies row 0, 1, ... 7.",
                 20, CHALK, line_spacing=0.8, t2c={"out_reg": C_COLOR})
        note.move_to([0, -3.45, 0])
        self.play(FadeIn(note), run_time=0.4)
        self.stage()
        self.clear_stage()

        # ---------- 7. one flag behind ----------
        self.one_flag_behind()

    def one_flag_behind(self):
        # timeline: flags going in, and what each exit_flag lets the writer save
        x0, u = -5.2, 0.075
        axis = Arrow([x0 - 0.2, 0.9, 0], [x0 + (EXITS[-1] + 12) * u, 0.9, 0], buff=0, color=DIM, stroke_width=2,
                     max_tip_length_to_length_ratio=0.02)
        ax_l = T("cycles", 16, DIM).next_to(axis, RIGHT, buff=0.1)
        ins, outs = VGroup(), VGroup()
        names = [f"tile {o}" for o in range(P)] + ["FLUSH"]
        saves = ["nothing yet"] + [f"saves C tile {o}" for o in range(P)]
        for o in range(P + 1):
            xi = x0 + o * L * u
            xe = x0 + EXITS[o] * u
            fi = VGroup(Line([xi, 0.75, 0], [xi, 1.05, 0], color=FLAG, stroke_width=4),
                        T(names[o], 16, FLAG if o < P else DIM).move_to([xi, 1.3, 0]))
            col = RED if o == 0 else (TILE_COLORS[o - 1])
            fe = VGroup(Line([xe, 0.75, 0], [xe, 0.45, 0], color=col, stroke_width=4),
                        T(saves[o], 16, col).move_to([xe, 0.15, 0]))
            ins.add(fi)
            outs.add(fe)
        in_l = T("flag goes in", 18, FLAG).move_to([x0 - 0.1, 1.75, 0], aligned_edge=LEFT)
        out_l = T("exit_flag comes out", 18, CHALK).move_to([x0 - 0.1, -0.3, 0], aligned_edge=LEFT)

        self.play(GrowArrow(axis), FadeIn(ax_l), FadeIn(in_l), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(f) for f in ins], lag_ratio=0.2), run_time=0.8)
        self.play(FadeIn(out_l), LaggedStart(*[FadeIn(f) for f in outs], lag_ratio=0.2), run_time=1.0)
        skip = SurroundingRectangle(outs[0], color=RED, buff=0.08)
        flush = VGroup(SurroundingRectangle(ins[-1][1], color=DIM, buff=0.06),
                       SurroundingRectangle(outs[-1][1], color=DIM, buff=0.06))
        self.play(Create(skip), run_time=0.4)

        # writer FSM: IDLE -> WAIT -> ROW_COPY, back to WAIT
        def state(name, x, color=CHALK):
            c = Circle(0.72, color=color, stroke_width=3)
            t = Text(name, font=MONO, font_size=16, color=color).move_to(c)
            return VGroup(c, t).move_to([x, -1.45, 0])

        idle, wait, copy = state("IDLE", -3.6), state("WAIT", -0.6), state("ROW_COPY", 2.6, GOLD)
        e1 = Arrow(idle.get_right(), wait.get_left(), buff=0.08, color=CHALK, stroke_width=3)
        e2 = Arrow(wait.get_right(), copy.get_left(), buff=0.08, color=CHALK, stroke_width=3)
        l1 = Text("exit_flag", font=MONO, font_size=15, color=FLAG).next_to(e1, UP, buff=0.08)
        l2 = Text("exit_flag", font=MONO, font_size=15, color=FLAG).next_to(e2, UP, buff=0.08)
        back = CurvedArrow(copy.get_bottom() + DOWN * 0.02, wait.get_bottom() + DOWN * 0.02, angle=-PI / 2.2,
                           color=DIM, stroke_width=2.5)
        back_l = T("after 8 rows", 15, DIM).next_to(back, DOWN, buff=0.05)
        skip_l = T("skips the first one", 16, RED).next_to(idle, LEFT, buff=0.25)
        fsm = VGroup(idle, wait, copy, e1, e2, l1, l2, back, back_l, skip_l)
        self.play(FadeIn(fsm), run_time=0.7)
        self.play(Create(flush), run_time=0.4)
        note = T("Each exit_flag saves the tile before it, so the writer waits one flag,\n"
                 "and FLUSH sends one extra flag to push out the last tile.", 19, CHALK, line_spacing=0.8)
        note.to_edge(DOWN, buff=0.25)
        self.play(FadeIn(note), run_time=0.4)
        self.stage()
        self.clear_stage()

    # =====================================================================
    # 8. THE FEEDER AND THE WRITER
    # =====================================================================
    def diagrams(self):
        self.retitle("The feeder and the writer")
        feeder = diagram("addr_controller-feeder_full_nov13.drawio.png")
        writer = diagram("addr_controller-writer_full_nov13.drawio.png")
        for im in (feeder, writer):
            im.set_height(5.7)
        Group(feeder, writer).arrange(RIGHT, buff=0.5).move_to([0, -0.55, 0])
        fl = T("feeder: reads A and B, sends the flag", 20, A_COLOR).next_to(feeder, UP, buff=0.12)
        wl = T("writer: catches exit_flag, saves C", 20, C_COLOR).next_to(writer, UP, buff=0.12)
        frame_f = SurroundingRectangle(feeder, color=FAINT, buff=0.04, stroke_width=1.5)
        frame_w = SurroundingRectangle(writer, color=FAINT, buff=0.04, stroke_width=1.5)
        self.play(FadeIn(feeder, shift=UP * 0.2), FadeIn(frame_f), FadeIn(fl), run_time=0.6)
        self.play(FadeIn(writer, shift=UP * 0.2), FadeIn(frame_w), FadeIn(wl), run_time=0.6)
        self.stage()
        self.play(*[FadeOut(m) for m in (feeder, writer, frame_f, frame_w, fl, wl)], run_time=0.5)

    # =====================================================================
    # 9-11. COMPUTE, ALL TOGETHER
    # =====================================================================
    def compute(self):
        self.retitle("COMPUTE, all together")
        t = ValueTracker(-3)
        view = ArrayView(0.4, 0.05, [1.0, -0.7, 0], queue=2)
        view.add_updater(lambda m: m.update_t(t.get_value()))

        # memory (top left) holding A, B and C
        mem = RoundedRectangle(corner_radius=0.12, width=2.6, height=2.6, color=CHALK, stroke_width=2.5)
        mem.move_to([-5.15, 1.3, 0])
        mem_l = Text("memory", font=MONO, font_size=20, color=CHALK).next_to(mem.get_top(), DOWN, buff=0.15)
        a_box = VGroup(Rectangle(width=0.9, height=0.42, color=A_COLOR, stroke_width=2).set_fill(A_COLOR, 0.2),
                       T("A", 20, A_COLOR))
        b_box = VGroup(Rectangle(width=0.9, height=0.42, color=B_COLOR, stroke_width=2).set_fill(B_COLOR, 0.2),
                       T("B", 20, B_COLOR))
        for bx in (a_box, b_box):
            bx[1].move_to(bx[0])
        VGroup(a_box, b_box).arrange(RIGHT, buff=0.25).move_to([-5.15, 1.85, 0])
        cmem = CMemory(0.42, [-5.15, 0.75, 0], outline=C_COLOR)
        cmem.add_updater(lambda m: m.update_t(t.get_value()))
        c_l = T("C", 20, C_COLOR).next_to(cmem, LEFT, buff=0.12)

        # addr_controller (bottom left): feeder + writer
        ctl = RoundedRectangle(corner_radius=0.12, width=2.6, height=1.6, color=CHALK, stroke_width=2.5)
        ctl.move_to([-5.15, -2.0, 0])
        ctl_l = Text("addr_controller", font=MONO, font_size=18, color=CHALK).next_to(ctl.get_top(), DOWN,
                                                                                      buff=0.13)
        halves = VGroup(T("feeder", 18, A_COLOR), T("writer", 18, C_COLOR)).arrange(RIGHT, buff=0.55)
        halves.move_to(ctl.get_center() + DOWN * 0.2)
        divider = DashedLine(ctl.get_center() + UP * 0.12, ctl.get_bottom() + UP * 0.12, color=FAINT,
                             dash_length=0.06)

        arr_l = Text("systolic_array", font=MONO, font_size=18, color=BLUE).next_to(view.cells, DOWN, buff=0.15)

        # wires
        L_ = view.cells.get_left()[0]
        R_ = view.cells.get_right()[0]
        TOP = view.cells.get_top()[1]
        BOT = view.cells.get_bottom()[1]
        qx = L_ - 2 * view.pitch - 0.1      # left end of the A queue
        qy = TOP + 2 * view.pitch + 0.1     # top end of the B queue
        mid = view.cy((AS - 1) / 2)
        w_addr = wire([ctl.get_top(), mem.get_bottom()], "addr_a/b/c", [-4.3, -0.6, 0])
        w_a = wire([[mem.get_right()[0], 0.35, 0], [-2.35, 0.35, 0], [-2.35, mid, 0], [qx, mid, 0]],
                   "A column", [-3.15, 0.55, 0])
        w_flag = wire([[ctl.get_right()[0], -1.6, 0], [-2.05, -1.6, 0], [-2.05, -1.05, 0], [-2.05, mid - 0.05, 0]],
                      "entry_flag", [-3.0, -1.4, 0])
        join = Dot([-2.05, mid, 0], radius=0.06, color=DIM)
        w_b = wire([[mem.get_right()[0], 2.35, 0], [view.cx((AS - 1) / 2), 2.35, 0], [view.cx((AS - 1) / 2), qy, 0]],
                   "B row", [-1.2, 2.55, 0])
        w_exit = wire([[R_ - view.pitch / 2, BOT, 0], [R_ - view.pitch / 2, -3.15, 0], [-5.15, -3.15, 0],
                       ctl.get_bottom()], "exit_flag", [-2.6, -2.97, 0])
        w_c = wire([[R_, view.cy(0), 0], [3.35, view.cy(0), 0], [3.35, 2.95, 0], [-5.15, 2.95, 0], mem.get_top()],
                   "C rows", [1.5, 3.15, 0])
        wires = VGroup(w_addr, w_a, w_flag, w_b, w_exit, w_c)

        def act(n):
            feeding = 0 <= n < S
            cp = copy_at(n) is not None
            return {
                "addr": feeding or cp, "a": feeding, "b": feeding,
                "flag": feeding and n % L == 0, "exit": n in EXITS, "c": cp,
            }

        def wires_upd(m):
            a = act(math.floor(t.get_value()))
            light(w_addr, a["addr"], CHALK)
            light(w_a, a["a"], A_COLOR)
            light(w_b, a["b"], B_COLOR)
            light(w_flag, a["flag"], FLAG)
            light(w_exit, a["exit"], FLAG)
            light(w_c, a["c"], C_COLOR)
            join.set_color(FLAG if a["flag"] else (A_COLOR if a["a"] else DIM))

        wires.add_updater(wires_upd)

        # readouts (right)
        rx = 3.65
        cyc = Readout(lambda n: f"cycle {max(n, 0)}", [rx, 1.75, 0], 24, GOLD)
        fd = Readout(feeder_text, [rx, 1.1, 0], 16, A_COLOR)
        wt = Readout(lambda n: writer_text(n).replace(",  row", "\n  row"), [rx, 0.35, 0], 16, C_COLOR)
        bs = Readout(lambda n: f"busy cells: {busy(n)} / 64", [rx, -0.45, 0], 19, CHALK)
        reads = VGroup(cyc, fd, wt, bs)
        for r in reads:
            r.show(-3)

        self.play(Create(mem), FadeIn(mem_l), FadeIn(a_box), FadeIn(b_box), FadeIn(cmem), FadeIn(c_l),
                  Create(ctl), FadeIn(ctl_l), FadeIn(halves), Create(divider), run_time=0.8)
        self.play(FadeIn(view.cells), FadeIn(arr_l), run_time=0.5)
        self.play(LaggedStart(*[Create(w[0]) for w in wires], lag_ratio=0.15),
                  LaggedStart(*[GrowArrow(w[1]) for w in wires], lag_ratio=0.15),
                  *[FadeIn(w[2]) for w in wires], FadeIn(join), run_time=1.2)
        self.add(view, wires, *reads)
        self.stage()

        # ---------- 10. run until C tile 0 is saved ----------
        first_saved = EXITS[1] + AS + 1
        self.run(t, -3, first_saved, 0.17, reads)
        n1 = T("C tile 0 is saved while tiles 1 and 2 are still streaming in.", 20, CHALK).move_to([0.6, -3.62, 0])
        self.play(FadeIn(n1), run_time=0.3)
        self.stage()

        # ---------- 11. run to the end ----------
        self.play(FadeOut(n1), run_time=0.2)
        self.run(t, first_saved, T_END, 0.11, reads)
        n2 = T(f"{P * TN} tile multiplies, back to back, then one FLUSH: every C tile saved.", 20, CHALK)
        n2.move_to([0.6, -3.62, 0])
        self.play(FadeIn(n2), run_time=0.3)
        self.stage()
        self.clear_stage()

    # =====================================================================
    # 12. HAND-OFF
    # =====================================================================
    def hand_off(self):
        self.retitle("Keeping the array busy")
        last = max(t for t in range(T_END) if busy(t) > 0) + 1
        ch_x0, ch_y0, ch_w, ch_h = -5.6, -2.4, 11.0, 3.8
        bw = ch_w / last
        x_axis = Line([ch_x0, ch_y0, 0], [ch_x0 + ch_w, ch_y0, 0], color=DIM, stroke_width=2)
        y_axis = Line([ch_x0, ch_y0, 0], [ch_x0, ch_y0 + ch_h, 0], color=DIM, stroke_width=2)
        top = DashedLine([ch_x0, ch_y0 + ch_h, 0], [ch_x0 + ch_w, ch_y0 + ch_h, 0], color=FAINT, dash_length=0.06)
        y_l = VGroup(T("64", 16, DIM).next_to(top.get_start(), LEFT, buff=0.1),
                     T("0", 16, DIM).next_to(y_axis.get_start(), LEFT, buff=0.1))
        x_l = T("cycle", 16, DIM).next_to(x_axis, DOWN, buff=0.12)
        ttl = T("busy cells per cycle, this job", 18, DIM).next_to(x_axis, DOWN, buff=0.12).align_to(x_axis, RIGHT)
        bars = VGroup()
        for tt in range(last):
            nb = busy(tt)
            bar = Rectangle(width=bw * 0.85, height=max(ch_h * nb / 64, 0.001), stroke_width=0)
            bar.set_fill(BLUE, 0.85)
            bar.move_to([ch_x0 + (tt + 0.5) * bw, ch_y0, 0], aligned_edge=DOWN)
            bars.add(bar)
        self.play(FadeIn(VGroup(x_axis, y_axis, top, y_l, x_l, ttl)), run_time=0.4)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.02), run_time=1.6)
        full = [tt for tt in range(last) if busy(tt) == 64]
        brace = BraceBetweenPoints([ch_x0 + full[0] * bw, ch_y0 + ch_h + 0.15, 0],
                                   [ch_x0 + (full[-1] + 1) * bw, ch_y0 + ch_h + 0.15, 0], UP, color=GOLD)
        b_t = T("all 64 cells busy, tile after tile", 20, GOLD).next_to(brace, UP, buff=0.08)
        self.play(GrowFromCenter(brace), FadeIn(b_t), run_time=0.6)
        bench = T("How close real layers get: in the benchmarks.", 20, DIM).move_to([0, -3.05, 0])
        nxt = T("Next: getting the matrices onto the board, UART  →", 24, CHALK).next_to(bench, DOWN, buff=0.2)
        self.play(FadeIn(bench), run_time=0.3)
        self.play(FadeIn(nxt, shift=RIGHT * 0.2), run_time=0.4)
        self.stage(0.6)
