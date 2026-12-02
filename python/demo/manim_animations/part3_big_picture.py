"""
Part 3: The big picture.
PC sends A and B over UART (LOAD), the board multiplies (COMPUTE),
then sends C and the cycle count back (READBACK). Python does ReLU and
rescaling, then runs the next layer the same way.

Render:  manim -pql part3_big_picture.py BigPicture
"""

from common import *


class BigPicture(StageScene):
    def construct(self):
        title = self.header("The big picture")

        # ---------- state strip (the top-level FSM) ----------
        names = ["IDLE", "LOAD", "COMPUTE", "READBACK", "DONE"]
        boxes = VGroup()
        for n in names:
            label = T(n, 20)
            box = RoundedRectangle(corner_radius=0.12, width=2.2, height=0.6,
                                   color=DIM, stroke_width=2)
            boxes.add(VGroup(box, label))
        boxes.arrange(RIGHT, buff=0.32).move_to(UP * 2.55)
        arrows = VGroup(*[
            Arrow(boxes[i].get_right(), boxes[i + 1].get_left(), buff=0.06,
                  stroke_width=2, color=DIM, max_tip_length_to_length_ratio=0.35)
            for i in range(len(boxes) - 1)
        ])
        fsm = VGroup(boxes, arrows)

        # ---------- PC ----------
        pc_box = RoundedRectangle(corner_radius=0.2, width=3.2, height=3.6,
                                  color=CHALK, stroke_width=2).move_to([-4.9, -0.85, 0])
        pc_label = T("PC  (Python)", 24).next_to(pc_box.get_top(), DOWN, buff=0.22)
        pc_a = self.matrix_icon("A", 0.75, CHALK).move_to(pc_box.get_center() + [-0.65, 0.35, 0])
        pc_b = self.matrix_icon("B", 0.75, CHALK).move_to(pc_box.get_center() + [0.65, 0.35, 0])

        # ---------- FPGA ----------
        fpga_box = RoundedRectangle(corner_radius=0.2, width=7.0, height=4.4,
                                    color=CHALK, stroke_width=2).move_to([2.75, -0.85, 0])
        fpga_label = T("FPGA board", 24).next_to(fpga_box.get_top(), DOWN, buff=0.22)

        mem_box = RoundedRectangle(corner_radius=0.12, width=1.7, height=3.25,
                                   color=DIM, stroke_width=2).move_to(fpga_box.get_center() + [-2.3, -0.25, 0])
        mem_label = T("memory", 20, DIM).next_to(mem_box, UP, buff=0.08)
        slots = VGroup(*[self.matrix_icon(n, 0.72, DIM) for n in "ABC"]).arrange(DOWN, buff=0.28)
        slots.move_to(mem_box)

        cell = 0.24
        array = cell_grid(8, 8, cell, BLUE, stroke=1.5, fill_opacity=0.08)
        array.move_to(fpga_box.get_center() + [1.2, 0.2, 0])
        array_label = T("8×8 systolic array", 20, LIGHT_BLUE).next_to(array, UP, buff=0.15)

        counter_box = RoundedRectangle(corner_radius=0.1, width=2.6, height=0.5,
                                       color=DIM, stroke_width=2).next_to(array, DOWN, buff=0.22)
        counter_label = T("cycle counter", 18, DIM).move_to(counter_box)

        # ---------- UART wire ----------
        wire_start = pc_box.get_right() + [0, -0.85, 0]
        wire_end = [mem_box.get_left()[0], wire_start[1], 0]
        wire = Line(wire_start, wire_end, color=CHALK, stroke_width=3)
        wire_label = T("UART", 22).next_to(wire, UP, buff=0.12)
        wire_note = T("one byte at a time", 16, DIM).next_to(wire, DOWN, buff=0.12)

        self.play(Write(title), run_time=0.8)
        self.play(Create(pc_box), Write(pc_label), Create(fpga_box), Write(fpga_label), run_time=1.2)
        self.play(FadeIn(pc_a), FadeIn(pc_b),
                  Create(mem_box), FadeIn(mem_label), FadeIn(slots),
                  Create(array), FadeIn(array_label),
                  Create(counter_box), FadeIn(counter_label), run_time=1.2)
        self.play(Create(wire), FadeIn(wire_label), run_time=0.8)
        self.play(FadeIn(fsm, shift=DOWN * 0.2))
        self.highlight(boxes, 0)
        self.stage()

        # ---------- LOAD ----------
        self.highlight(boxes, 1)
        self.play(FadeIn(wire_note))
        self.send_bytes(wire_start, wire_end, 14, CHALK)
        self.play(self.fill_icon(slots[0], CHALK), run_time=0.5)
        self.send_bytes(wire_start, wire_end, 14, CHALK)
        self.play(self.fill_icon(slots[1], CHALK), run_time=0.5)
        self.stage()

        # ---------- COMPUTE ----------
        self.highlight(boxes, 2)
        feed_a = Arrow(slots[0].get_right(), array.get_left() + UP * 0.5, buff=0.1,
                       color=CHALK, stroke_width=2, max_tip_length_to_length_ratio=0.12)
        feed_b = Arrow(slots[1].get_right(), array.get_left() + DOWN * 0.3, buff=0.1,
                       color=CHALK, stroke_width=2, max_tip_length_to_length_ratio=0.12)
        self.play(GrowArrow(feed_a), GrowArrow(feed_b), counter_box.animate.set_color(GOLD),
                  counter_label.animate.set_color(GOLD), run_time=0.6)

        track = Rectangle(width=2.4, height=0.12, color=DIM, stroke_width=1)
        track.next_to(counter_box, DOWN, buff=0.15)
        prog = Rectangle(width=0.001, height=0.12, stroke_width=0).set_fill(GOLD, 1)
        prog.align_to(track, LEFT).align_to(track, DOWN)
        ticks_note = T("counts COMPUTE cycles", 16, GOLD).next_to(track, DOWN, buff=0.08)
        self.play(FadeIn(track), FadeIn(ticks_note), run_time=0.3)
        self.add(prog)
        for wave in range(3):
            anims = []
            for idx, sq in enumerate(array):
                r, c = divmod(idx, 8)
                d = r + c
                anims.append(Succession(
                    Wait(d * 0.06),
                    sq.animate(run_time=0.15).set_fill(BLUE, 0.85),
                    sq.animate(run_time=0.35).set_fill(BLUE, 0.08),
                ))
            target = Rectangle(width=2.4 * (wave + 1) / 3, height=0.12, stroke_width=0).set_fill(GOLD, 1)
            target.align_to(track, LEFT).align_to(track, DOWN)
            self.play(AnimationGroup(*anims), Transform(prog, target, rate_func=linear), run_time=1.4)
        ticks = VGroup(track, prog)
        self.play(self.fill_icon(slots[2], BLUE), run_time=0.6)
        self.stage()

        # ---------- READBACK ----------
        self.highlight(boxes, 3)
        self.play(FadeOut(feed_a), FadeOut(feed_b), run_time=0.3)
        self.send_bytes(wire_end, wire_start, 14, LIGHT_BLUE)
        cycles_byte = Square(0.16, color=GOLD).set_fill(GOLD, 1).move_to(counter_box)
        self.add(cycles_byte)
        self.play(cycles_byte.animate.move_to(wire_end), run_time=0.5)
        self.play(cycles_byte.animate.move_to(wire_start), run_time=0.8)
        self.remove(cycles_byte)

        pc_c = self.matrix_icon("C", 0.75, LIGHT_BLUE).move_to(pc_box.get_center() + [-0.65, -0.85, 0])
        self.fill_icon_now(pc_c, BLUE)
        pc_cycles = VGroup(
            RoundedRectangle(corner_radius=0.08, width=1.0, height=0.45, color=GOLD, stroke_width=2),
            T("cycles", 16, GOLD),
        ).move_to(pc_box.get_center() + [0.65, -0.85, 0])
        self.play(FadeIn(pc_c, scale=0.8), FadeIn(pc_cycles, scale=0.8),
                  counter_box.animate.set_color(DIM), counter_label.animate.set_color(DIM),
                  FadeOut(ticks), FadeOut(ticks_note))
        self.stage()

        # ---------- DONE, then the next layer ----------
        self.highlight(boxes, 4)
        self.wait(0.3)
        self.highlight(boxes, 0)
        relu = T("ReLU + rescale in Python,\nthen the next layer", 20, CHALK, line_spacing=0.8)
        relu.next_to(pc_box, DOWN, buff=0.2)
        loop = CurvedArrow(pc_c.get_bottom() + DOWN * 0.05, pc_a.get_left() + LEFT * 0.05,
                           angle=-PI * 0.9, color=GOLD, stroke_width=2.5)
        self.play(FadeIn(relu), Create(loop), run_time=0.9)
        self.play(*[self.unfill_icon(s) for s in slots], run_time=0.5)
        layers = T("× 3 layers", 26, GOLD).next_to(relu, RIGHT, buff=0.5)
        self.play(FadeIn(layers, scale=1.2))
        self.stage(1.0)

    # ---------- helpers ----------
    def matrix_icon(self, name, side, color):
        g = grid_square(4, side, color=color, stroke=2)
        lbl = T(name, 22, color).move_to(g)
        lbl.add_background_rectangle(color=BG, opacity=0.8, buff=0.04)
        return VGroup(g, lbl)

    def fill_icon(self, icon, color):
        return icon[0][0].animate.set_fill(color, 0.35).set_stroke(color)

    def fill_icon_now(self, icon, color):
        icon[0][0].set_fill(color, 0.35).set_stroke(color)

    def unfill_icon(self, icon):
        return icon[0][0].animate.set_fill(BG, 0).set_stroke(DIM)

    def send_bytes(self, start, end, n, color):
        dots = [Square(0.13, color=color, stroke_width=0).set_fill(color, 1).move_to(start) for _ in range(n)]
        anims = [Succession(FadeIn(d, run_time=0.05), d.animate(run_time=0.7, rate_func=linear).move_to(end),
                            FadeOut(d, run_time=0.05)) for d in dots]
        self.play(LaggedStart(*anims, lag_ratio=0.12), run_time=2.0)

    def highlight(self, boxes, i):
        anims = []
        for k, b in enumerate(boxes):
            on = k == i
            anims.append(b[0].animate.set_stroke(GOLD if on else DIM, 3 if on else 2)
                         .set_fill(GOLD if on else BG, 0.15 if on else 0))
            anims.append(b[1].animate.set_color(GOLD if on else CHALK))
        self.play(*anims, run_time=0.4)
