"""
Part 1: Introduction. One slide: the title and all three of us.

Render:  manim -pql part1_intro.py Intro
"""

from common import *

TEAM = [
    ("Eitan Boruchov", ["First-Year Engineering", "going for Computer Engineering"]),
    ("Parker Kemp", ["Computer Engineering"]),
    ("Barry Wang", ["Electrical Engineering"]),
]


class Intro(StageScene):
    skip_reversing = True  # reversed clips are only for manim-slides present mode, not the .pptx
    def construct(self):
        title = T("A Matrix Multiplication Accelerator", 46, CHALK)
        sub = T("an 8×8 systolic array on an FPGA, talking to a PC over UART", 24, DIM)
        top = VGroup(title, sub).arrange(DOWN, buff=0.35).move_to(UP * 1.7)

        people = VGroup()
        for name, lines in TEAM:
            nm = T(name, 32, CHALK)
            info = VGroup(*[T(l, 19, DIM) for l in lines]).arrange(DOWN, buff=0.1)
            people.add(VGroup(nm, info).arrange(DOWN, buff=0.25))
        people.arrange(RIGHT, buff=1.1, aligned_edge=UP).move_to(DOWN * 1.2)
        rule = Line(LEFT * 5.5, RIGHT * 5.5, color=FAINT, stroke_width=2).move_to(UP * 0.15)

        self.play(Write(title), run_time=1.4)
        self.play(FadeIn(sub, shift=UP * 0.15), Create(rule), run_time=0.7)
        self.play(LaggedStart(*[FadeIn(p, shift=UP * 0.2) for p in people], lag_ratio=0.2), run_time=1.0)
        self.stage()
