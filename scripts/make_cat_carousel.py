#!/usr/bin/env python3
"""
Build pre-composited "carousel frame" images for the Dashboard's cat page.

Each output frame is a full W x H image: the current cat photo in the
middle, with a thin sliver of the previous/next photo peeking in at the
top/bottom edges, plus small position dots (bottom-right) showing which
frame you're on. The Kindle side just displays whichever frame is current
with a plain ImageWidget -- same mechanism already used for the calendar
and countdown pages -- so there's no new on-device compositing code to
get wrong.

Input: a directory of already-prepared cat photos (grayscale, cover-cropped
to WxH -- i.e. the existing NN_cat.png files refresh.sh produces).
Output: carousel_01.png .. carousel_NN.png in the same directory, one per
input photo, each referencing its correct neighbours for the slivers.

Usage: make_cat_carousel.py <dir> [W] [H]
    <dir> should contain NN_cat.png files (e.g. 01_cat.png, 02_cat.png, ...).
    Writes carousel_NN.png alongside them. Re-run whenever the set of cat
    photos changes (new upload, reorder, etc.) to keep frames in sync.
"""
import sys
import glob
import os
import re
from PIL import Image, ImageDraw

SLIVER = 28
DOT_SIZE = 6
DOT_GAP = 14
DOT_MARGIN = 16


def cover_crop(im, w, h):
    im = im.convert("L")
    src_w, src_h = im.size
    scale = max(w / src_w, h / src_h)
    new_w, new_h = int(round(src_w * scale)), int(round(src_h * scale))
    im = im.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - w) // 2
    top = (new_h - h) // 2
    return im.crop((left, top, left + w, top + h))


def build_frame(prev_im, cur_im, next_im, idx, n, w, h):
    canvas = Image.new("L", (w, h), 255)
    main_h = h - 2 * SLIVER

    canvas.paste(prev_im.crop((0, h - SLIVER, w, h)), (0, 0))
    canvas.paste(next_im.crop((0, 0, w, SLIVER)), (0, h - SLIVER))
    main_crop = cur_im.crop((0, SLIVER // 2, w, SLIVER // 2 + main_h))
    canvas.paste(main_crop, (0, SLIVER))

    draw = ImageDraw.Draw(canvas)
    draw.line([(0, SLIVER), (w, SLIVER)], fill=0, width=1)
    draw.line([(0, h - SLIVER), (w, h - SLIVER)], fill=0, width=1)

    total_w = n * DOT_GAP
    x0 = w - total_w - DOT_MARGIN
    y0 = h - SLIVER - 20
    for i in range(n):
        cx = x0 + i * DOT_GAP
        r = DOT_SIZE // 2
        if i == idx:
            draw.ellipse([cx - r, y0 - r, cx + r, y0 + r], fill=0)
        else:
            draw.ellipse([cx - r, y0 - r, cx + r, y0 + r], outline=0, width=1)

    return canvas


def main(img_dir, w=600, h=800):
    paths = sorted(
        p for p in glob.glob(os.path.join(img_dir, "*_cat.png"))
        if re.match(r"^\d\d_cat\.png$", os.path.basename(p))
    )
    if not paths:
        print(f"No NN_cat.png files found in {img_dir}", file=sys.stderr)
        return 1

    prepped = [cover_crop(Image.open(p), w, h) for p in paths]
    n = len(prepped)

    for i in range(n):
        prev_im = prepped[(i - 1) % n]
        cur_im = prepped[i]
        next_im = prepped[(i + 1) % n]
        frame = build_frame(prev_im, cur_im, next_im, i, n, w, h)
        out_path = os.path.join(img_dir, f"carousel_{i+1:02d}.png")
        frame.save(out_path)
        print(f"wrote {out_path}")

    # Clean up stale carousel frames from a previous, larger cat set.
    existing = sorted(glob.glob(os.path.join(img_dir, "carousel_*.png")))
    keep = {os.path.join(img_dir, f"carousel_{i+1:02d}.png") for i in range(n)}
    for p in existing:
        if p not in keep:
            os.remove(p)
            print(f"removed stale {p}")

    return 0


if __name__ == "__main__":
    img_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 800
    sys.exit(main(img_dir, w, h))
