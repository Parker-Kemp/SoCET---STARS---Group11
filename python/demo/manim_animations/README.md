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

## Part 3: the systolic array (Dec 2026)

Same look as parts 1 and 2. Barry presents it; it ends by handing off to the tiling controller.

| File | Scene | Slides (one click each) |
| --- | --- | --- |
| `part3_systolic.py` | `Systolic` | 13: the grid, one cell (running_sum on out_reg), four cycles, the next flag, array_grid.sv loops, one 8×8 multiply (staircase, first cycle, full run, busy chart), staggering (memory, shift registers, shift_reg.sv), hand-off |

The code on screen is read straight from `rtl/systolic_array/*.sv`, so it follows any RTL change.

```bash
SLIDES=1 manim -qh part3_systolic.py Systolic
manim-slides convert Systolic "renders/Part 3 systolic.pptx" --to pptx
```

## Part 4: the tiling controller (Dec 2026)

Same look as parts 1 to 3. Eitan presents it, right after Barry's part 3; it ends by handing off to UART.

| File | Scene | Slides (one click each) |
| --- | --- | --- |
| `part4_tiling_controller.py` | `TilingController` | 14: one tile at a time vs back to back, tiles (A 16×24 · B 24×16) in three stops (sliced, first C tile, the rest), the formula + ⌈n/8⌉ trick, the flag wave (2), catching exit_flag, one flag behind, feeder + writer diagrams, COMPUTE layout, run to C tile 0 saved, run to wdone, busy chart + hand-off to UART |

The array simulation is a timing model of the RTL (flag every tiles_n × 8 cycles, FLUSH flag at the end,
exit_flag from cell (7,7), writer IDLE → WAIT → ROW_COPY). It leaves out the one-cycle memory read delay,
so its cycle numbers are the model's, not a waveform's. The diagrams slide reads
`diagrams/addr_controller/*_nov13.drawio.png`, so re-exporting those updates the slide.

```bash
SLIDES=1 manim -qh part4_tiling_controller.py TilingController
manim-slides convert TilingController "renders/Part 4 tiling controller.pptx" --to pptx
```

If the diagrams slide fails with `ValueError: Invalid mode for data type`, that's a Pillow 13 bug with
manim's image rendering: `pip install "pillow<11.3"` fixes it.
