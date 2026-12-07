#!/usr/bin/env python3
"""
Mockup for a new Dashboard page: a "tear-away calendar" style year-countdown
page. Matches the visual language already used on the calendar+weather page
(boxed/bold DejaVu, dot-matrix accents) but as its own full-screen page.

Usage: make_countdown_mockup.py YYYY-MM-DD [out.png]
"""
import sys
import random
import numpy as np
from datetime import date, timedelta
from PIL import Image, ImageDraw, ImageFont

W, H = 600, 800
BG = 255
FG = 0

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
SERIF_BOLD = FONT_DIR + "DejaVuSerif-Bold.ttf"
SERIF = FONT_DIR + "DejaVuSerif.ttf"
SANS = FONT_DIR + "DejaVuSans.ttf"
SANS_BOLD = FONT_DIR + "DejaVuSans-Bold.ttf"

MARGIN = 36


def text_w(draw, s, font):
    bbox = draw.textbbox((0, 0), s, font=font)
    return bbox[2] - bbox[0]


def center_text(draw, cx, y, s, font, fill=FG):
    w = text_w(draw, s, font)
    draw.text((cx - w / 2, y), s, font=font, fill=fill)


def jagged_points(y, amplitude=7, step=18, seed=42):
    import random
    rnd = random.Random(seed)
    pts = [(0, y)]
    x = 0
    while x < W:
        x += step
        pts.append((min(x, W), y + rnd.randint(-amplitude, amplitude)))
    return pts


def torn_edge(draw, y, amplitude=7, step=18):
    """A ragged, torn-paper edge across the top of the page."""
    pts = jagged_points(y, amplitude, step)
    draw.polygon(pts + [(W, 0), (0, 0)], fill=BG)
    draw.line(pts, fill=FG, width=2, joint="curve")


def ring_hole(draw, cx, cy, r=10):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=FG, width=2, fill=BG)


def render_page(today):
    """Renders the full tear-away countdown page for the given date. Returns a PIL Image."""
    img = Image.new("L", (W, H), BG)
    draw = ImageDraw.Draw(img)

    day_of_year = today.timetuple().tm_yday
    year_len = 366 if (today.year % 4 == 0 and (today.year % 100 != 0 or today.year % 400 == 0)) else 365
    days_left = year_len - day_of_year

    f_month = ImageFont.truetype(SANS_BOLD, 26)
    f_huge = ImageFont.truetype(SERIF_BOLD, 220)
    f_label = ImageFont.truetype(SANS_BOLD, 30)
    f_sub = ImageFont.truetype(SANS, 22)
    f_small = ImageFont.truetype(SANS, 16)
    f_small_bold = ImageFont.truetype(SANS_BOLD, 16)

    torn_edge(draw, 34)
    ring_hole(draw, W * 0.28, 17)
    ring_hole(draw, W * 0.72, 17)

    y = 68
    center_text(draw, W / 2, y, today.strftime("%B %Y").upper(), f_month)

    y = 150
    num = str(days_left)
    w = text_w(draw, num, f_huge)
    draw.text((W / 2 - w / 2, y), num, font=f_huge, fill=FG)

    y = 410
    center_text(draw, W / 2, y, "DAYS LEFT IN " + str(today.year), f_label)

    y += 46
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=FG, width=2)

    y += 20
    center_text(draw, W / 2, y, f"Today is day {day_of_year} of {year_len}", f_sub)

    y += 40
    month_letters = "JFMAMJJASOND"
    bar_x0, bar_x1 = MARGIN, W - MARGIN
    seg_gap = 4
    seg_w = (bar_x1 - bar_x0 - 11 * seg_gap) / 12
    bar_h = 26
    for m in range(12):
        x0 = bar_x0 + m * (seg_w + seg_gap)
        x1 = x0 + seg_w
        center_text(draw, (x0 + x1) / 2, y, month_letters[m], f_small_bold)
    y += 24
    for m in range(12):
        x0 = bar_x0 + m * (seg_w + seg_gap)
        x1 = x0 + seg_w
        month_num = m + 1
        if month_num <= today.month:
            draw.rectangle([x0, y, x1, y + bar_h], fill=FG)
        else:
            draw.rectangle([x0, y, x1, y + bar_h], outline=FG, width=2)
    y += bar_h + 10

    y += 44
    center_text(draw, W / 2, y, "WEEKS THIS YEAR", f_label)
    y += 40
    weeks_elapsed = day_of_year // 7
    cols, rows = 13, 4
    grid_w = W - 2 * MARGIN
    cell_x = grid_w / cols
    cell_y = 33
    r = 11
    start_x = MARGIN + cell_x / 2
    for i in range(cols * rows):
        col = i % cols
        row = i // cols
        cx = start_x + col * cell_x
        cy = y + row * cell_y
        if i < weeks_elapsed:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=FG)
        else:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=FG, width=2)

    y_footer = H - 22
    center_text(draw, W / 2, y_footer, f"Day {day_of_year} of {today.year} · updated " + today.strftime("%b %-d"), f_small_bold)

    return img


def _diagonal_jitter(seed=7, amplitude=26, step=22):
    """
    Jitter values indexed along the tear's own length (the x-y axis), so the
    boundary reads as a ragged torn edge rather than a razor-straight line.
    Returns a function u -> jitter, smoothly defined for any real u via
    piecewise-linear interpolation between jittered sample points spaced
    `step` apart.
    """
    rnd = random.Random(seed)
    u_min, u_max = -H, W  # full possible range of x - y over the canvas
    samples = {}
    u = u_min - step
    while u <= u_max + step:
        samples[u] = rnd.uniform(-amplitude, amplitude)
        u += step

    keys = sorted(samples)

    def jitter(u):
        # find bracketing sample points and linearly interpolate
        import bisect
        i = bisect.bisect_right(keys, u) - 1
        i = max(0, min(i, len(keys) - 2))
        u0, u1 = keys[i], keys[i + 1]
        v0, v1 = samples[u0], samples[u1]
        t = (u - u0) / (u1 - u0) if u1 != u0 else 0
        return v0 + (v1 - v0) * t

    return jitter


def tear_transition_frames(from_date, to_date, n_frames=7):
    """
    Composites a diagonal tear line sweeping from the bottom-right corner to
    the top-left corner, revealing to_date's page through from_date's page
    as it goes. Returns a list of PIL Images (the animation frames, forward
    order: frac 0 -> fully old, frac 1 -> fully new).
    """
    old_img = render_page(from_date)
    new_img = render_page(to_date)
    old_arr = np.array(old_img)
    new_arr = np.array(new_img)

    yy, xx = np.mgrid[0:H, 0:W]
    s = xx + yy  # constant along the "\" diagonal; the tear's travel axis
    u = xx - yy  # position along the tear line itself; the jitter axis

    s_min, s_max = 0, W + H
    jitter = _diagonal_jitter()

    frames = []
    for i in range(n_frames + 1):
        frac = i / n_frames
        # threshold shrinks from s_max (nothing revealed) to s_min (all
        # revealed), so the revealed region grows out from the bottom-right
        # corner toward the top-left corner as frac increases
        threshold = s_max - frac * (s_max - s_min)

        if 0 < frac < 1:
            # pre-sample jitter on a coarse grid along u, then broadcast --
            # far cheaper than calling the python jitter() per-pixel
            u_coarse = np.arange(u.min(), u.max() + 22, 22)
            j_coarse = np.array([jitter(float(val)) for val in u_coarse])
            j_per_pixel = np.interp(u, u_coarse, j_coarse)
            mask = s >= (threshold + j_per_pixel)
        elif frac <= 0:
            mask = np.zeros_like(s, dtype=bool)
        else:
            mask = np.ones_like(s, dtype=bool)

        frame_arr = np.where(mask, new_arr, old_arr)
        frame = Image.fromarray(frame_arr.astype(np.uint8))

        if 0 < frac < 1:
            draw = ImageDraw.Draw(frame)
            # trace the jagged boundary itself for a crisp torn-edge line
            pts = []
            for px in range(0, W + 1, 4):
                # for this column, find the y where the (jittered) boundary falls
                col_u = px - np.arange(H)
                j_col = np.interp(col_u, u_coarse, j_coarse)
                col_mask = (px + np.arange(H)) >= (threshold + j_col)
                idx = np.argmax(col_mask) if col_mask.any() else H
                pts.append((px, idx))
            draw.line(pts, fill=FG, width=3, joint="curve")

        frames.append(frame)
    return frames


if __name__ == "__main__":
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    out = sys.argv[2] if len(sys.argv) > 2 else "countdown_mockup.png"
    render_page(d).save(out)
    print("Saved", out)
