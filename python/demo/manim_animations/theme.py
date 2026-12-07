"""
Shared look for the new deck (parts 1 and 2, and later parts if we keep it).

Look: dark ink background with a faint dot grid, Inter type (bundled in fonts/),
one color per idea:
    TEAL   = the systolic array / compute
    BLUE   = matrix A and the LOAD stage
    CORAL  = matrix B
    VIOLET = matrix C and the READBACK stage
    GOLD   = whatever we're pointing at right now

The old 3Blue1Brown-style scenes still use common.py, untouched.

Every scene inherits Deck. Call self.stage() at the end of each slide:
  - plain `manim`: just a short wait
  - SLIDES=1 (manim-slides): a pause point, one click per slide
"""

import os
from pathlib import Path

import manimpango
from manim import *

HAS_SLIDES = os.environ.get("SLIDES") == "1"
if HAS_SLIDES:
    from manim_slides import Slide as _Base
else:
    _Base = Scene

# ---------- fonts ----------
_FONT_DIR = Path(__file__).parent / "fonts"
for _f in sorted(_FONT_DIR.glob("Inter*.otf")):
    manimpango.register_font(str(_f))
SANS = "Inter"
DISPLAY = "Inter Display"

# ---------- colors ----------
BG = "#0B0F19"
SURFACE = "#131A28"
LINE = "#263045"
DOTS = "#222B3D"
TEXT = "#EEF1F6"
MUTED = "#8C96A8"
FAINT = "#566074"

TEAL = "#2DD4BF"
BLUE = "#6C9EFF"
CORAL = "#F7896B"
VIOLET = "#B794F6"
GOLD = "#F6C177"

config.background_color = BG

TEAM_TAG = "SoCET STARS  ·  Group 11"


def txt(s, size=24, color=TEXT, weight="NORMAL", font=SANS, **kw):
    """Text in the deck's font. weight: NORMAL, MEDIUM, SEMIBOLD, BOLD."""
    return Text(s, font=font, font_size=size, color=color, weight=weight, **kw)


def left_at(mob, x):
    """Move mob so its left edge sits at x."""
    mob.shift(RIGHT * (x - mob.get_left()[0]))
    return mob


def dot_grid(step=0.5, radius=0.013, color=DOTS):
    xs = np.arange(-7.0, 7.01, step)
    ys = np.arange(-3.75, 3.76, step)
    return VGroup(*[Dot([x, y, 0], radius=radius, color=color) for x in xs for y in ys])


def pill(label, color=MUTED, size=15, h=0.42, pad=0.28, fill_opacity=0.0, weight="MEDIUM"):
    t = txt(label, size, color, weight=weight)
    box = RoundedRectangle(corner_radius=h / 2, width=t.width + 2 * pad, height=h,
                           stroke_color=color, stroke_width=1.4).set_fill(color, fill_opacity)
    t.move_to(box)
    return VGroup(box, t)


def cell_grid(rows, cols, side, gap, color=TEAL, stroke=1.4, fill_opacity=0.06, radius=None):
    """rows x cols rounded squares. Index with g[r * cols + c]."""
    g = VGroup()
    r_ = side * 0.18 if radius is None else radius
    for r in range(rows):
        for c in range(cols):
            s = RoundedRectangle(corner_radius=r_, width=side, height=side,
                                 stroke_color=color, stroke_width=stroke).set_fill(color, fill_opacity)
            s.move_to([c * (side + gap), -r * (side + gap), 0])
            g.add(s)
    return g.move_to(ORIGIN)


def matrix_block(n, side, color, label=None, label_size=20, gap=None):
    """A small n x n matrix drawn as cells, with an optional label underneath."""
    gap = side * 0.12 if gap is None else gap
    cells = cell_grid(n, n, side, gap, color=color, stroke=1.2, fill_opacity=0.0)
    if label is None:
        return VGroup(cells)
    lbl = txt(label, label_size, color, weight="SEMIBOLD").next_to(cells, DOWN, buff=0.16)
    return VGroup(cells, lbl)


def diag_wave(cells, n, color, peak=0.85, rest=0.06, delay=0.06, up=0.15, down=0.4):
    """One diagonal pulse through an n x n grid of cells (like data moving through the array)."""
    anims = []
    for idx, sq in enumerate(cells):
        r, c = divmod(idx, n)
        anims.append(Succession(
            Wait((r + c) * delay),
            sq.animate(run_time=up).set_fill(color, peak),
            sq.animate(run_time=down).set_fill(color, rest),
        ))
    return AnimationGroup(*anims)


class Deck(_Base):
    part_label = ""      # e.g. "01  ·  Introduction", shown bottom-right
    section_tag = ""     # small colored tag above the title

    def stage(self, wait=0.35):
        """End of one slide: a click in manim-slides, a short wait otherwise."""
        self.wait(wait)
        if HAS_SLIDES:
            self.next_slide()

    # ---------- frame ----------
    def frame_in(self, footer=True):
        """Background dots and footer, added instantly so every slide shares them."""
        self.add(dot_grid())
        if footer:
            left = left_at(txt(TEAM_TAG, 13, FAINT, weight="MEDIUM"), -6.4).set_y(-3.72)
            right = txt(self.part_label, 13, FAINT, weight="MEDIUM")
            right.shift(RIGHT * (6.4 - right.get_right()[0])).set_y(-3.72)
            self.add(left, right)

    # ---------- header ----------
    def make_header(self, title, tag=None, tag_color=TEAL):
        tag = self.section_tag if tag is None else tag
        bar = Line(ORIGIN, RIGHT * 0.32, stroke_width=3, color=tag_color)
        t = txt(tag.upper(), 15, tag_color, weight="SEMIBOLD")
        t.next_to(bar, RIGHT, buff=0.14)
        tag_g = VGroup(bar, t)
        left_at(tag_g, -6.4).set_y(3.38)
        h = txt(title, 40, TEXT, weight="SEMIBOLD", font=DISPLAY)
        left_at(h, -6.4).set_y(2.82)
        return VGroup(tag_g, h)

    def header_in(self, title, tag=None, tag_color=TEAL):
        self.hdr = self.make_header(title, tag, tag_color)
        tag_g, h = self.hdr
        self.play(Create(tag_g[0]), FadeIn(tag_g[1], shift=RIGHT * 0.15), run_time=0.5)
        self.play(FadeIn(h, shift=UP * 0.2), run_time=0.6)

    def header_swap(self, title):
        old = self.hdr[1]
        new = left_at(txt(title, 40, TEXT, weight="SEMIBOLD", font=DISPLAY), -6.4).set_y(2.82)
        self.play(FadeOut(old, shift=UP * 0.25), FadeIn(new, shift=UP * 0.25), run_time=0.6)
        self.hdr[1] = new  # keep the group pointing at what's on screen
