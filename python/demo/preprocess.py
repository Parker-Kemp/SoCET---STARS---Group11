"""
Digit preprocessing shared by training and the drawing app.

Both sides call preprocess(image) so the network always sees images
prepared the exact same way.

Input:  a 2D grayscale image, white digit on black background.
        Any size. Values can be 0-255 (uint8) or 0.0-1.0 (float).
Output: a 16x16 float32 array with values from 0.0 to 1.0.

Steps (same idea as how MNIST itself was made, scaled down to 16x16):
  1. Crop to the digit.
  2. Pad to a square so the digit keeps its shape.
  3. Shrink to 12x12 by averaging pixels, then brighten (see BRIGHTNESS).
  4. Place it in a 16x16 image so its center of mass is in the middle.
"""

import numpy as np
from PIL import Image

OUT_SIZE = 16       # final image is 16x16
DIGIT_SIZE = 12     # digit fits in a 12x12 box, leaving a margin (MNIST uses 20 of 28)
THRESHOLD = 0.1     # pixels brighter than this count as "ink" when cropping
BRIGHTNESS = 1.5    # after shrinking, the brightest pixel is set to 1.0, then everything
                    # is multiplied by this. Raise it (1.5 to 2.0) if strokes still look faint.
                    # Values above 1.0 also make thin strokes look thicker.


def preprocess(image):
    img = _to_float(image)

    # 1. Crop to the digit
    rows = np.where(img.max(axis=1) > THRESHOLD)[0]
    cols = np.where(img.max(axis=0) > THRESHOLD)[0]
    if len(rows) == 0:
        return np.zeros((OUT_SIZE, OUT_SIZE), dtype=np.float32)  # blank drawing
    img = img[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]

    # 2. Pad to a square, digit in the middle
    h, w = img.shape
    side = max(h, w)
    square = np.zeros((side, side), dtype=np.float32)
    top = (side - h) // 2
    left = (side - w) // 2
    square[top:top + h, left:left + w] = img

    # 3. Shrink by averaging (BOX = each output pixel is the average of its area)
    small = Image.fromarray(square, mode="F").resize((DIGIT_SIZE, DIGIT_SIZE), Image.BOX)
    small = np.asarray(small, dtype=np.float32)

    # Brighten: thin strokes get averaged with black and turn gray when shrunk,
    # so stretch the brightest pixel back to 1.0, then apply BRIGHTNESS
    small = np.clip(small / small.max() * BRIGHTNESS, 0.0, 1.0)

    # 4. Place in 16x16 so the center of mass lands at the center
    cy, cx = _center_of_mass(small)
    center = (OUT_SIZE - 1) / 2  # 7.5
    max_offset = OUT_SIZE - DIGIT_SIZE  # 4, keeps the digit fully inside
    top = int(np.clip(round(center - cy), 0, max_offset))
    left = int(np.clip(round(center - cx), 0, max_offset))

    out = np.zeros((OUT_SIZE, OUT_SIZE), dtype=np.float32)
    out[top:top + DIGIT_SIZE, left:left + DIGIT_SIZE] = small
    return out


def _to_float(image):
    """Turn any 2D image into float32 values from 0.0 to 1.0."""
    img = np.asarray(image, dtype=np.float32)
    if img.ndim != 2:
        raise ValueError(f"expected a 2D grayscale image, got shape {img.shape}")
    if img.max() > 1.0:
        img = img / 255.0
    return img


def _center_of_mass(img):
    """Brightness-weighted average row and column."""
    total = img.sum()
    rows = np.arange(img.shape[0])
    cols = np.arange(img.shape[1])
    cy = (img.sum(axis=1) * rows).sum() / total
    cx = (img.sum(axis=0) * cols).sum() / total
    return cy, cx


def load_image(path, invert=False):
    """For testing: load a PNG/JPG as grayscale.
    Use invert=True if you drew black on white (e.g. in Preview or Paint)."""
    img = np.asarray(Image.open(path).convert("L"), dtype=np.float32) / 255.0
    return 1.0 - img if invert else img


if __name__ == "__main__":
    # Quick test: python preprocess.py my_digit.png [--invert]
    import sys

    if len(sys.argv) < 2:
        print("usage: python preprocess.py image.png [--invert]")
        sys.exit(1)

    result = preprocess(load_image(sys.argv[1], invert="--invert" in sys.argv))

    # Print it as text so you can see what the chip will receive
    for row in result:
        print("".join(" .:-=+*#%@"[min(int(v * 10), 9)] for v in row))

    # Save an enlarged copy to look at
    Image.fromarray((result * 255).astype(np.uint8)).resize((160, 160), Image.NEAREST).save("preview_16x16.png")
    print("saved preview_16x16.png")