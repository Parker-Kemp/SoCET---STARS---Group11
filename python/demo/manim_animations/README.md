# Manim scenes for the presentation (parts 3 to 5)

3Blue1Brown look: black background, Computer Modern serif (bundled in `fonts/`, no LaTeX needed), blue = our array, red = sequential design, yellow = highlight.

| File | Scene | Part | Stages (one click each with manim-slides) |
| --- | --- | --- | --- |
| `part3_big_picture.py` | `BigPicture` | 3 | setup, LOAD, COMPUTE, READBACK, next layer |
| `part4_tiling.py` | `Tiling` | 4 | matrices, padding + tiles, first output tile, all tiles, tile-step rule |
| `part4_systolic.py` | `SystolicTile` | 4 | one cell up close, staircase input, first cycle, full run, check the answer, 8×8 |
| `part5_why_it_matters.py` | `WhyItMatters` | 5 | sequential, best case, what we get, idle cells, linked pair |

`common.py` holds the colors, font and the `StageScene` base class. `renders/` has 1080p60 renders of each scene.

## Render

From this folder, with the `.venv` active:

```bash
manim -pql part4_systolic.py SystolicTile   # quick preview, 480p
manim -qh  part4_systolic.py SystolicTile   # 1080p60 for the deck
```

## Part 5 numbers

`part5_why_it_matters.py` shows `X×` and `Y%` until the board numbers are in. Then set, at the top of the file:

```python
MEASURED = (36096, 1233)  # (useful multiply-adds, compute cycles), totals from the benchmark table
```

Speedup and utilization are both computed from those two counts, so they match the table.

## Export to PowerPoint (phase 4)

manim-slides 5.7 crashes on manim 0.22 (`ManimConfig has no attribute 'write_to_movie'`). manim 0.21.0 works:

```bash
pip install "manim==0.21.0" manim-slides
SLIDES=1 manim-slides render part4_tiling.py Tiling
manim-slides convert Tiling Tiling.pptx --to pptx
```

`SLIDES=1` turns every `self.stage()` into a pause point. Without it the scenes render as plain videos.

## Parts 1 and 2 (Dec 2026)

Same 3Blue1Brown look as the other scenes (`common.py`). In part 2, A = light blue, B = green, C = gold, matching part 4, and the matrices are the same ones as `part4_systolic.py`, so C[0][0] = 5 in both.

| File | Scene | Slides (one click each) |
| --- | --- | --- |
| `part1_intro.py` | `Intro` | title and all three of us (one slide) |
| `part2_overview.py` | `Overview` | how matrix multiplication works, where it shows up, what we built, one job start to finish (LOAD → COMPUTE → READBACK) |

```bash
SLIDES=1 manim -qh part1_intro.py Intro
SLIDES=1 manim -qh part2_overview.py Overview
manim-slides convert Intro Overview "renders/Parts 1-2.pptx" --to pptx
```

`theme.py` and the Inter fonts in `fonts/` are from a dropped design and no scene uses them.
