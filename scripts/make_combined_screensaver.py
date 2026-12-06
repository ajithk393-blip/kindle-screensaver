#!/usr/bin/env python3
"""
Generates a single Kindle screensaver PNG: calendar (events + birthdays) on
the main area, with a narrow weather sidebar down the right edge sharing the
same dot-matrix icon language as the cat/weather work. One image, no
separate weather screen in the rotation.

Usage: make_combined_screensaver.py calendar_data.json weather_data.json [out.png]
"""
import json
import math
import sys
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

W, H = 600, 800
BG = 255
FG = 0

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
SERIF_BOLD = FONT_DIR + "DejaVuSerif-Bold.ttf"
SERIF = FONT_DIR + "DejaVuSerif.ttf"
SANS = FONT_DIR + "DejaVuSans.ttf"
SANS_BOLD = FONT_DIR + "DejaVuSans-Bold.ttf"
SANS_OBLIQUE = FONT_DIR + "DejaVuSans-Oblique.ttf"

SIDEBAR_W = 150
MAIN_MARGIN = 30
SIDEBAR_MARGIN = 14


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def days_since(today, date_label):
    for year_offset in (0, -1, 1):
        try:
            candidate = datetime.strptime(f"{date_label} {today.year + year_offset}", "%b %d %Y")
        except ValueError:
            continue
        return (today - candidate).days
    return 0


def dot(draw, cx, cy, r, fill=FG):
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], fill=fill)


def draw_sun_badge(draw, cx, cy, scale=1.0):
    r_disk = 11 * scale
    dot_r = 2.6 * scale
    for ang in range(0, 360, 24):
        rad = math.radians(ang)
        for rr in (0, r_disk * 0.55, r_disk * 0.95):
            dot(draw, cx + rr * math.cos(rad), cy + rr * math.sin(rad), dot_r, FG)
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        for step in (1, 2):
            rr = r_disk + step * (5 * scale)
            dot(draw, cx + rr * math.cos(rad), cy + rr * math.sin(rad), dot_r * 0.85, FG)


def draw_cloud_badge(draw, cx, cy, scale=1.0):
    dot_r = 2.6 * scale
    puffs = [(-10, -2, 7), (0, -7, 9), (10, -2, 7), (18, 2, 5), (-16, 3, 5)]
    for dx, dy, rad in puffs:
        for ang in range(0, 360, 40):
            a = math.radians(ang)
            x = cx + dx * scale + rad * scale * 0.9 * math.cos(a)
            y = cy + dy * scale + rad * scale * 0.9 * math.sin(a)
            dot(draw, x, y, dot_r, FG)


def draw_rain_badge(draw, cx, cy, scale=1.0):
    draw_cloud_badge(draw, cx, cy - 6 * scale, scale * 0.85)
    dot_r = 2.4 * scale
    for dx in (-14, -2, 10, 20):
        x0 = cx + dx * scale
        y0 = cy + 10 * scale
        for step in range(3):
            dot(draw, x0 - step * 1.5 * scale, y0 + step * 5 * scale, dot_r, FG)


def draw_flame_badge(draw, cx, cy, scale=1.0):
    dot_r = 2.6 * scale
    rows = [
        (0, -20, 2), (0, -12, 5), (-4, -4, 4), (4, -4, 4),
        (0, 2, 7), (-6, 8, 4), (6, 8, 4), (0, 14, 5), (0, 20, 3),
    ]
    for dx, dy, rad in rows:
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            x = cx + dx * scale + rad * scale * 0.5 * math.cos(a)
            y = cy + dy * scale + rad * scale * 0.5 * math.sin(a)
            dot(draw, x, y, dot_r, FG)


BADGES = {"sunny": draw_sun_badge, "clouds": draw_cloud_badge, "rain": draw_rain_badge}


def draw_calendar(draw, data, main_w):
    margin = MAIN_MARGIN
    content_w = main_w - 2 * margin
    y = 40

    today = datetime.strptime(data["today"], "%Y-%m-%d")

    f_day = ImageFont.truetype(SANS, 22)
    f_date = ImageFont.truetype(SERIF_BOLD, 54)
    f_month = ImageFont.truetype(SERIF, 26)

    day_name = today.strftime("%A").upper()
    draw.text((margin, y), day_name, font=f_day, fill=FG)
    y += 32

    date_str = today.strftime("%-d")
    month_str = today.strftime("%B %Y")
    draw.text((margin, y), date_str, font=f_date, fill=FG)
    date_w = draw.textlength(date_str, font=f_date)
    draw.text((margin + date_w + 14, y + 20), month_str, font=f_month, fill=FG)
    y += 78

    draw.line([(margin, y), (main_w - margin, y)], fill=FG, width=2)
    y += 26

    f_section = ImageFont.truetype(SANS_BOLD, 20)
    f_item_title = ImageFont.truetype(SANS_BOLD, 22)
    f_item_date = ImageFont.truetype(SANS_BOLD, 20)
    f_small = ImageFont.truetype(SANS_OBLIQUE, 16)

    box_w = 94
    box_gap = 14
    row_min_h = 38

    def draw_row(y, label, name, past=False):
        lines = wrap_text(draw, name, f_item_title, content_w - box_w - box_gap)
        lines = lines[:2] or [name]
        text_block_h = 26 * len(lines)
        row_h = max(row_min_h, text_block_h + 16)

        draw.rounded_rectangle([(margin, y), (margin + box_w, y + row_h)], radius=8, outline=FG, width=2)
        lw = draw.textlength(label, font=f_item_date)
        lh = f_item_date.size
        draw.text((margin + (box_w - lw) / 2, y + (row_h - lh) / 2 - 4), label, font=f_item_date, fill=FG)

        text_x = margin + box_w + box_gap
        text_y = y + (row_h - text_block_h) / 2
        for i, line in enumerate(lines):
            ly = text_y + i * 26
            draw.text((text_x, ly), line, font=f_item_title, fill=FG)
            if past and i == len(lines) - 1:
                tw = draw.textlength(line, font=f_item_title)
                draw.line([(text_x, ly + 14), (text_x + tw, ly + 14)], fill=FG, width=2)

        return y + row_h + 8

    draw.text((margin, y), "UPCOMING", font=f_section, fill=FG)
    y += 36

    events = data.get("events", [])
    if not events:
        draw.text((margin, y), "Nothing on the calendar.", font=f_small, fill=FG)
        y += 28
    else:
        for ev in events:
            if y > 480:
                break
            y = draw_row(y, ev["date_label"], ev["title"])

    y += 6
    draw.line([(margin, y), (main_w - margin, y)], fill=FG, width=1)
    y += 26

    draw.text((margin, y), "BIRTHDAYS THIS MONTH", font=f_section, fill=FG)
    y += 36

    birthdays = data.get("birthdays", [])
    if not birthdays:
        draw.text((margin, y), "None this month.", font=f_small, fill=FG)
        y += 28
    else:
        for bd in birthdays:
            passed = days_since(today, bd["date_label"])
            if passed > 2:
                continue
            if y > 755:
                break
            y = draw_row(y, bd["date_label"], bd["name"], past=passed > 0)

    f_tiny = ImageFont.truetype(SANS, 12)
    ts = "updated " + datetime.now().strftime("%b %-d, %-I:%M %p")
    tw = draw.textlength(ts, font=f_tiny)
    draw.text((main_w - margin - tw, H - 28), ts, font=f_tiny, fill=100)


def draw_weather_sidebar(draw, wdata, x0, w):
    m = SIDEBAR_MARGIN
    x = x0 + m
    cw = w - 2 * m
    y = 34

    f_label = ImageFont.truetype(SANS_BOLD, 16)
    f_temp = ImageFont.truetype(SANS_BOLD, 30)
    f_desc = ImageFont.truetype(SANS, 13)
    f_fact_label = ImageFont.truetype(SANS_BOLD, 13)
    f_fact = ImageFont.truetype(SANS_OBLIQUE, 13)

    draw.text((x, y), "WEATHER", font=f_label, fill=FG)
    y += 24
    loc_lines = wrap_text(draw, wdata["location"], f_desc, cw)
    for line in loc_lines:
        draw.text((x, y), line, font=f_desc, fill=FG)
        y += 16
    y += 6
    draw.line([(x, y), (x0 + w - m, y)], fill=FG, width=1)
    y += 20

    def day_block(label, hi, lo, desc, condition, y):
        draw.text((x, y), label, font=f_label, fill=FG)
        label_w = draw.textlength(label, font=f_label)
        badge_fn = BADGES.get(condition, draw_cloud_badge)
        badge_cx = min(x + label_w + 32, x0 + w - m - 12)
        badge_fn(draw, badge_cx, y + 9, scale=0.5)
        y += 26
        draw.text((x, y), f"{hi}°/{lo}°", font=f_temp, fill=FG)
        y += 36
        if hi is not None and hi >= 30:
            draw_flame_badge(draw, x + 14, y + 10, scale=0.6)
            draw.text((x + 30, y), "extreme heat", font=f_desc, fill=FG)
            y += 20
        for line in wrap_text(draw, desc, f_desc, cw)[:3]:
            draw.text((x, y), line, font=f_desc, fill=FG)
            y += 16
        return y + 10

    y = day_block("TODAY", wdata["today_high"], wdata["today_low"], wdata["today_desc"],
                   wdata.get("today_condition", "clouds"), y)
    draw.line([(x, y), (x0 + w - m, y)], fill=FG, width=1)
    y += 16
    y = day_block("TOMORROW", wdata["tomorrow_high"], wdata["tomorrow_low"], wdata["tomorrow_desc"],
                   wdata.get("tomorrow_condition", "clouds"), y)

    y += 10
    draw.line([(x, y), (x0 + w - m, y)], fill=FG, width=1)
    y += 18
    draw.text((x, y), "FACT OF THE DAY", font=f_fact_label, fill=FG)
    y += 20
    for line in wrap_text(draw, wdata["fact"], f_fact, cw):
        if y > H - 40:
            break
        draw.text((x, y), line, font=f_fact, fill=FG)
        y += 17


def main():
    cal_path = sys.argv[1] if len(sys.argv) > 1 else "calendar_data.json"
    weather_path = sys.argv[2] if len(sys.argv) > 2 else "weather_sample.json"
    out_path = sys.argv[3] if len(sys.argv) > 3 else "screensaver.png"

    with open(cal_path) as f:
        cal_data = json.load(f)
    with open(weather_path) as f:
        wdata = json.load(f)

    img = Image.new("L", (W, H), BG)
    draw = ImageDraw.Draw(img)

    main_w = W - SIDEBAR_W
    draw.line([(main_w, 20), (main_w, H - 20)], fill=FG, width=2)

    draw_calendar(draw, cal_data, main_w)
    draw_weather_sidebar(draw, wdata, main_w, SIDEBAR_W)

    img.save(out_path)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
