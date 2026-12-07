"""
Shared look and helpers for the presentation scenes.

Look: 3Blue1Brown style. Black background, Computer Modern serif text
(bundled in fonts/, so no LaTeX install is needed), his blue / yellow / red.
BLUE = our systolic array, RED = the sequential (one multiplier) design,
YELLOW = whatever we're pointing at right now.

Every scene inherits StageScene. Call self.stage() at the end of each stage:
  - rendered with plain `manim`, it is just a short wait
  - rendered with SLIDES=1 manim-slides render ..., it becomes a pause point
    (one click per stage)
"""

import os
from pathlib import Path

import manimpango
from manim import *

# manim-slides is opt-in (SLIDES=1), because manim-slides 5.7 crashes on manim 0.22.
# Plain `manim` renders always work.
HAS_SLIDES = False
_Base = Scene
if os.environ.get("SLIDES") == "1":
    from manim_slides import Slide as _Base
    HAS_SLIDES = True

# ---------- font: CMU Serif (Computer Modern, the LaTeX font) ----------
_FONT_DIR = Path(__file__).parent / "fonts"
for _f in _FONT_DIR.glob("*.ttf"):
    manimpango.register_font(str(_f))
FONT = "CMU Serif"

# ---------- colors (manim's 3b1b palette) ----------
BG = "#000000"
CHALK = "#FFFFFF"
DIM = "#888888"        # GREY_C: secondary text, inactive outlines
FAINT = "#333333"      # idle cells, inner grid lines
BLUE = "#58C4DD"       # BLUE_C
LIGHT_BLUE = "#9CDCEB" # BLUE_B
RED = "#FC6255"        # RED_C
GOLD = "#FFFF00"       # YELLOW_C, used for highlights
GREEN = "#83C167"      # GREEN_C

config.background_color = BG


def T(text, size=28, color=CHALK, **kw):
    """Plain text in the talk's font."""
    # CMU Serif reads smaller than a sans font at the same size, hence the 1.1
    return Text(text, font_size=size * 1.1, color=color, font=FONT, **kw)


class StageScene(_Base):
    def stage(self, wait=0.4):
        """End of one stage: a pause point in manim-slides, a short wait otherwise."""
        self.wait(wait)
        if HAS_SLIDES:
            self.next_slide()

    def header(self, text):
        """Small title in the top-left corner."""
        h = T(text, 34, CHALK).to_corner(UL, buff=0.45)
        return h


def grid_square(n, side, color=CHALK, stroke=2, fill=None, fill_opacity=0.0, inner_color=FAINT):
    """A square cut into an n x n grid (outer border + faint inner lines)."""
    outer = Square(side, color=color, stroke_width=stroke)
    if fill:
        outer.set_fill(fill, fill_opacity)
    lines = VGroup()
    step = side / n
    for k in range(1, n):
        x = -side / 2 + k * step
        lines.add(Line([x, -side / 2, 0], [x, side / 2, 0], stroke_width=1, color=inner_color))
        lines.add(Line([-side / 2, x, 0], [side / 2, x, 0], stroke_width=1, color=inner_color))
    return VGroup(outer, lines)


def cell_grid(rows, cols, side, color=BLUE, stroke=2, gap=0.0, fill_opacity=0.15):
    """rows x cols separate squares (used for the array of processing cells)."""
    g = VGroup()
    for r in range(rows):
        for c in range(cols):
            s = Square(side, color=color, stroke_width=stroke).set_fill(color, fill_opacity)
            s.move_to([c * (side + gap), -r * (side + gap), 0])
            g.add(s)
    g.move_to(ORIGIN)
    return g
