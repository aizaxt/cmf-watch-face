#!/usr/bin/env python3
"""Generate CMF Watch Pro 2 Modular Grid watch face project for Xiaomi Watch Color Sport.

Target: Xiaomi Watch Color Sport (DeviceType="1", 454x454 round AMOLED, radius 227)
Format: Mi Create / EasyFace (.fprj XML + PNG sprites + AOD sub-project)
"""

from __future__ import annotations

import math
import os
import shutil
import xml.etree.ElementTree as ET
import zipfile
from xml.dom import minidom

from PIL import Image, ImageDraw

BASE_DIR = "/home/antigravity/cmf-watch-face"
PROJECT_NAME = "CMF_Nothing_Modular"
PROJECT_DIR = os.path.join(BASE_DIR, PROJECT_NAME)
IMAGES_DIR = os.path.join(PROJECT_DIR, "images")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output")
AOD_DIR = os.path.join(PROJECT_DIR, "AOD")
AOD_IMAGES_DIR = os.path.join(AOD_DIR, "images")
AOD_OUTPUT_DIR = os.path.join(AOD_DIR, "output")
ZIP_PATH = os.path.join(BASE_DIR, f"{PROJECT_NAME}_ColorSport.zip")

WATCH_SIZE = 454
WATCH_CENTER = 227
WATCH_RADIUS = 227
PREVIEW_SIZE = 246
WATCHFACE_ID = "167892041"
DEVICE_TYPE = "1"  # xiaomi_color_sport
SS = 4  # 4x supersampling for crisp anti-aliased dots and arcs

# Color Palette
OLED_BLACK = (0, 0, 0, 255)
TRANSPARENT = (0, 0, 0, 0)
CARD_BG = (20, 21, 23, 255)       # #141517
CARD_BORDER = (38, 40, 44, 255)   # #26282C
INNER_BG = (28, 30, 34, 255)      # #1C1E22
INNER_BORDER = (45, 48, 54, 255)  # #2D3036
ARC_TRACK = (42, 45, 50, 255)     # #2A2D32
PRIMARY_WHITE = (244, 244, 242, 255)  # #F4F4F2
MUTED_GRAY = (128, 132, 139, 255)     # #80848B
MONTH_GRAY = (160, 164, 171, 255)     # #A0A4AB
MICRO_GRAY = (92, 96, 102, 255)       # #5C6066
BEZEL_DOT_DIM = (38, 40, 44, 255)     # #26282C
BEZEL_DOT_MAJOR = (82, 85, 92, 255)   # #52555C
CMF_ORANGE = (255, 77, 0, 255)        # #FF4D00

# AOD Palette (dimmer OLED-safe)
AOD_RING = (29, 31, 34, 255)          # #1D1F22
AOD_TIME = (200, 202, 205, 255)       # #C8CACD
AOD_DAY = (176, 180, 186, 255)        # #B0B4BA
AOD_WEEK = (128, 132, 139, 255)       # #80848B

# 5x7 dot-matrix bitmap font
FONT_5X7: dict[str, list[str]] = {
    "0": [
        ".###.",
        "#...#",
        "#..##",
        "#.#.#",
        "##..#",
        "#...#",
        ".###.",
    ],
    "1": [
        "..#..",
        ".##..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ],
    "2": [
        ".###.",
        "#...#",
        "....#",
        "..##.",
        ".#...",
        "#....",
        "#####",
    ],
    "3": [
        ".###.",
        "#...#",
        "....#",
        "..##.",
        "....#",
        "#...#",
        ".###.",
    ],
    "4": [
        "...#.",
        "..##.",
        ".#.#.",
        "#..#.",
        "#####",
        "...#.",
        "...#.",
    ],
    "5": [
        "#####",
        "#....",
        "####.",
        "....#",
        "....#",
        "#...#",
        ".###.",
    ],
    "6": [
        ".###.",
        "#...#",
        "#....",
        "####.",
        "#...#",
        "#...#",
        ".###.",
    ],
    "7": [
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        ".#...",
        ".#...",
    ],
    "8": [
        ".###.",
        "#...#",
        "#...#",
        ".###.",
        "#...#",
        "#...#",
        ".###.",
    ],
    "9": [
        ".###.",
        "#...#",
        "#...#",
        ".####",
        "....#",
        "#...#",
        ".###.",
    ],
    "A": [
        ".###.",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "B": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#...#",
        "#...#",
        "####.",
    ],
    "C": [
        ".###.",
        "#...#",
        "#....",
        "#....",
        "#....",
        "#...#",
        ".###.",
    ],
    "D": [
        "####.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "####.",
    ],
    "E": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#####",
    ],
    "F": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "G": [
        ".###.",
        "#...#",
        "#....",
        "#.###",
        "#...#",
        "#...#",
        ".###.",
    ],
    "H": [
        "#...#",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "I": [
        ".###.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ],
    "J": [
        "..###",
        "...#.",
        "...#.",
        "...#.",
        "#..#.",
        "#..#.",
        ".##..",
    ],
    "K": [
        "#...#",
        "#..#.",
        "#.#..",
        "##...",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "L": [
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#####",
    ],
    "M": [
        "#...#",
        "##.##",
        "#.#.#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
    ],
    "N": [
        "#...#",
        "##..#",
        "#.#.#",
        "#..##",
        "#...#",
        "#...#",
        "#...#",
    ],
    "O": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "P": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "Q": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "#..#.",
        ".##.#",
    ],
    "R": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "S": [
        ".####",
        "#....",
        "#....",
        ".###.",
        "....#",
        "....#",
        "####.",
    ],
    "T": [
        "#####",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "U": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "V": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
    ],
    "W": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "##.##",
        "#...#",
    ],
    "X": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        ".#.#.",
        "#...#",
        "#...#",
    ],
    "Y": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "Z": [
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#....",
        "#####",
    ],
    ":": [
        ".....",
        "..#..",
        "..#..",
        ".....",
        "..#..",
        "..#..",
        ".....",
    ],
    "/": [
        "....#",
        "...#.",
        "...#.",
        "..#..",
        ".#...",
        ".#...",
        "#....",
    ],
    "%": [
        "##..#",
        "##.#.",
        "...#.",
        "..#..",
        ".#...",
        ".#.##",
        "#..##",
    ],
    ".": [
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".##..",
        ".##..",
    ],
    "-": [
        ".....",
        ".....",
        ".....",
        ".###.",
        ".....",
        ".....",
        ".....",
    ],
    " ": [
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
    ],
}

# Clean dot-matrix icons (bitmaps drawn with circular dots)
ICON_BOLT = [
    "...##..",
    "..##...",
    ".##....",
    "######.",
    "...##..",
    "..##...",
    ".##....",
]

ICON_STEPS = [
    ".##.....",
    "###.....",
    "###..##.",
    ".##.###.",
    ".##.###.",
    "....###.",
    ".....##.",
    ".....##.",
]

ICON_BATTERY = [
    ".#######.",
    "#.......#",
    "#.#####.#",
    "#.#####.##",
    "#.#####.##",
    "#.#####.#",
    "#.......#",
    ".#######.",
]

ICON_HEART = [
    ".##.##.",
    "#######",
    "#######",
    "#######",
    ".#####.",
    "..###..",
    "...#...",
]

ICON_FLAME = [
    "...#...",
    "..##...",
    "..###..",
    ".##.##.",
    "##.#.##",
    "##...##",
    ".#####.",
]

WEEKDAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def new_ss_image(w: int, h: int, bg=TRANSPARENT) -> Image.Image:
    return Image.new("RGBA", (w * SS, h * SS), bg)


def finalize_ss(img: Image.Image, w: int, h: int) -> Image.Image:
    return img.resize((w, h), Image.Resampling.LANCZOS)


def draw_dot_grid(
    draw: ImageDraw.ImageDraw,
    pattern: list[str],
    x0: float,
    y0: float,
    pitch_x: float,
    pitch_y: float,
    dot_diameter: float,
    color: tuple[int, int, int, int],
    ghost_color: tuple[int, int, int, int] | None = None,
) -> None:
    """Draw a bitmap pattern using anti-aliased circular dots in supersampled coordinates."""
    r = dot_diameter * 0.5 * SS
    for row_idx, row in enumerate(pattern):
        cy = (y0 + (row_idx + 0.5) * pitch_y) * SS
        for col_idx, ch in enumerate(row):
            cx = (x0 + (col_idx + 0.5) * pitch_x) * SS
            if ch == "#":
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
            elif ghost_color is not None:
                gr = r * 0.72
                draw.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=ghost_color)


def render_dot_glyph(
    ch: str,
    width: int,
    height: int,
    color: tuple[int, int, int, int],
    dot_ratio: float = 0.78,
    pad_x: float = 0.0,
    pad_y: float = 0.0,
    ghost_color: tuple[int, int, int, int] | None = None,
) -> Image.Image:
    """Render a single 5x7 dot-matrix glyph centered into an exact width x height RGBA sprite."""
    pattern = FONT_5X7[ch]
    img = new_ss_image(width, height)
    draw = ImageDraw.Draw(img)
    inner_w = width - 2 * pad_x
    inner_h = height - 2 * pad_y
    pitch_x = inner_w / 5.0
    pitch_y = inner_h / 7.0
    dot_d = min(pitch_x, pitch_y) * dot_ratio
    draw_dot_grid(draw, pattern, pad_x, pad_y, pitch_x, pitch_y, dot_d, color, ghost_color)
    return finalize_ss(img, width, height)


def render_dot_text_sprite(
    text: str,
    width: int,
    height: int,
    color: tuple[int, int, int, int],
    dot_ratio: float = 0.78,
    char_gap_cols: float = 1.0,
    align: str = "center",
) -> Image.Image:
    """Render short dot-matrix text centered (or aligned) inside width x height RGBA image."""
    img = new_ss_image(width, height)
    draw = ImageDraw.Draw(img)
    draw_dot_text_on(
        draw,
        text,
        0,
        0,
        width,
        height,
        color,
        dot_ratio=dot_ratio,
        char_gap_cols=char_gap_cols,
        align=align,
    )
    return finalize_ss(img, width, height)


def draw_dot_text_on(
    draw: ImageDraw.ImageDraw,
    text: str,
    box_x: float,
    box_y: float,
    box_w: float,
    box_h: float,
    color: tuple[int, int, int, int],
    dot_ratio: float = 0.80,
    char_gap_cols: float = 1.0,
    align: str = "center",
) -> None:
    """Draw dot-matrix text fitted cleanly inside a bounding box on an existing SS canvas."""
    total_cols = 0.0
    for idx, ch in enumerate(text):
        cols = 2.0 if ch in ("/", ":", ".", " ") else 5.0
        if ch == " ":
            cols = 2.2
        total_cols += cols
        if idx < len(text) - 1:
            total_cols += char_gap_cols

    pitch = min(box_w / max(total_cols, 1.0), box_h / 7.0)
    text_w = total_cols * pitch
    text_h = 7.0 * pitch

    if align == "left":
        cur_x = box_x
    elif align == "right":
        cur_x = box_x + (box_w - text_w)
    else:
        cur_x = box_x + (box_w - text_w) * 0.5
    cur_y = box_y + (box_h - text_h) * 0.5
    dot_d = pitch * dot_ratio

    for idx, ch in enumerate(text):
        pat = FONT_5X7[ch]
        if ch == "/":
            trimmed = [r[0:5] for r in pat]
            # Use compact slash shifted left
            slim = ["...#", "..#.", "..#.", ".#..", "#...", "#...", "...."]
            # Actually keep crisp 5-row slope centered in 3 cols
            slim3 = ["..#", "..#", ".#.", ".#.", ".#.", "#..", "#.."]
            draw_dot_grid(draw, slim3, cur_x - 0.5 * pitch, cur_y, pitch, pitch, dot_d, color)
            cur_x += (2.0 + char_gap_cols) * pitch
        elif ch == " ":
            cur_x += (2.2 + char_gap_cols) * pitch
        elif ch in (":", "."):
            slim2 = [r[1:3] for r in pat]
            draw_dot_grid(draw, slim2, cur_x, cur_y, pitch, pitch, dot_d, color)
            cur_x += (2.0 + char_gap_cols) * pitch
        else:
            draw_dot_grid(draw, pat, cur_x, cur_y, pitch, pitch, dot_d, color)
            cur_x += (5.0 + char_gap_cols) * pitch


def draw_icon_on(
    draw: ImageDraw.ImageDraw,
    pattern: list[str],
    cx: float,
    cy: float,
    target_h: float,
    color: tuple[int, int, int, int],
    dot_ratio: float = 0.84,
) -> None:
    rows = len(pattern)
    cols = max(len(r) for r in pattern)
    pitch = target_h / rows
    w = cols * pitch
    h = rows * pitch
    draw_dot_grid(draw, pattern, cx - w * 0.5, cy - h * 0.5, pitch, pitch, pitch * dot_ratio, color)


def draw_arc_ss(
    img: Image.Image,
    cx: float,
    cy: float,
    radius: float,
    line_width: float,
    start_deg_cw12: float,
    end_deg_cw12: float,
    color: tuple[int, int, int, int],
    round_caps: bool = True,
) -> None:
    """Draw a smooth anti-aliased arc using 12-o'clock=0deg clockwise-positive angles."""
    # Convert cw-from-12 angles to Pillow standard (3-o'clock=0deg, clockwise positive in screen coords)
    start_p = start_deg_cw12 - 90.0
    end_p = end_deg_cw12 - 90.0
    if end_p <= start_p:
        return

    draw = ImageDraw.Draw(img)
    r_outer = (radius + line_width * 0.5) * SS
    r_inner = (radius - line_width * 0.5) * SS
    cxs, cys = cx * SS, cy * SS

    # Draw thick arc via pieslice minus inner circle (cleaner & gap-free at SS scale)
    layer = Image.new("RGBA", img.size, TRANSPARENT)
    ld = ImageDraw.Draw(layer)
    ld.pieslice([cxs - r_outer, cys - r_outer, cxs + r_outer, cys + r_outer], start_p, end_p, fill=color)
    ld.ellipse([cxs - r_inner, cys - r_inner, cxs + r_inner, cys + r_inner], fill=TRANSPARENT)

    if round_caps:
        cap_r = line_width * 0.5 * SS
        mid_r = radius * SS
        for deg in (start_p, end_p):
            rad = math.radians(deg)
            px = cxs + mid_r * math.cos(rad)
            py = cys + mid_r * math.sin(rad)
            ld.ellipse([px - cap_r, py - cap_r, px + cap_r, py + cap_r], fill=color)

    img.alpha_composite(layer)


def generate_arc_sprite(path: str, size: int, radius: float, line_width: float, color: tuple[int, int, int, int]) -> None:
    img = new_ss_image(size, size)
    draw_arc_ss(img, size * 0.5, size * 0.5, radius, line_width, -135.0, 135.0, color, round_caps=True)
    finalize_ss(img, size, size).save(path, "PNG")


def apply_circle_mask(img: Image.Image, radius: float) -> Image.Image:
    w, h = img.size
    mask_ss = Image.new("L", (w * SS, h * SS), 0)
    md = ImageDraw.Draw(mask_ss)
    cx, cy = w * 0.5 * SS, h * 0.5 * SS
    rs = radius * SS
    md.ellipse([cx - rs, cy - rs, cx + rs, cy + rs], fill=255)
    mask = mask_ss.resize((w, h), Image.Resampling.LANCZOS)
    out = img.copy()
    alpha = out.getchannel("A")
    combined = Image.composite(alpha, Image.new("L", (w, h), 0), mask)
    out.putalpha(combined)
    return out


def generate_bg_dial(path: str) -> None:
    img = new_ss_image(WATCH_SIZE, WATCH_SIZE, TRANSPARENT)
    draw = ImageDraw.Draw(img)
    c = WATCH_CENTER * SS
    r = WATCH_RADIUS * SS

    # Pure OLED black circular base
    draw.ellipse([c - r, c - r, c + r, c + r], fill=OLED_BLACK)

    # Subtle 60-dot outer ring at r=216
    ring_r = 216.0
    for i in range(60):
        angle = math.radians(i * 6.0 - 90.0)
        dx = (WATCH_CENTER + ring_r * math.cos(angle)) * SS
        dy = (WATCH_CENTER + ring_r * math.sin(angle)) * SS
        if i == 0:
            dot_r = 3.2 * SS
            col = CMF_ORANGE
        elif i % 5 == 0:
            dot_r = 2.0 * SS
            col = BEZEL_DOT_MAJOR
        else:
            dot_r = 1.15 * SS
            col = BEZEL_DOT_DIM
        draw.ellipse([dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r], fill=col)

    border_w = max(1, round(1.5 * SS))

    # Top Date Pill: x=123..331, y=42..84 (208x42, r=21)
    draw.rounded_rectangle(
        [123 * SS, 42 * SS, 331 * SS, 84 * SS],
        radius=21 * SS,
        fill=CARD_BG,
        outline=CARD_BORDER,
        width=border_w,
    )
    # Date vertical hairline divider at x=221, y=54..72
    draw.line([221 * SS, 54 * SS, 221 * SS, 72 * SS], fill=(54, 57, 64, 255), width=max(1, round(1.2 * SS)))

    # Hero Time Pill: x=50..404, y=98..214 (354x116, r=32)
    draw.rounded_rectangle(
        [50 * SS, 98 * SS, 404 * SS, 214 * SS],
        radius=32 * SS,
        fill=CARD_BG,
        outline=CARD_BORDER,
        width=border_w,
    )
    # Small CMF orange status dot + micro-label CMF // 01 top-left
    dot_x, dot_y, dot_r = 68 * SS, 111 * SS, 2.2 * SS
    draw.ellipse([dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r], fill=CMF_ORANGE)
    draw_dot_text_on(draw, "CMF // 01", 76, 107, 62, 8, (108, 112, 120, 255), dot_ratio=0.84, char_gap_cols=0.95, align="left")

    # Inner Seconds Capsule: x=332..392, y=122..200 (60x78, r=16)
    draw.rounded_rectangle(
        [332 * SS, 122 * SS, 392 * SS, 200 * SS],
        radius=16 * SS,
        fill=INNER_BG,
        outline=INNER_BORDER,
        width=max(1, round(1.2 * SS)),
    )
    # Micro-label SEC centered inside capsule at y=131
    draw_dot_text_on(draw, "SEC", 342, 131, 40, 9, CMF_ORANGE, dot_ratio=0.82, char_gap_cols=1.0, align="center")

    # Left Circular Card (Steps): center (148, 294), radius 66
    lx, ly, cr = 148 * SS, 294 * SS, 66 * SS
    draw.ellipse([lx - cr, ly - cr, lx + cr, ly + cr], fill=CARD_BG, outline=CARD_BORDER, width=border_w)
    draw_icon_on(draw, ICON_STEPS, 148, 260, 18, CMF_ORANGE, dot_ratio=0.86)
    draw_dot_text_on(draw, "STEPS", 121, 333, 54, 10, MUTED_GRAY, dot_ratio=0.80, char_gap_cols=1.0, align="center")

    # Right Circular Card (Battery): center (306, 294), radius 66
    rx, ry = 306 * SS, 294 * SS
    draw.ellipse([rx - cr, ry - cr, rx + cr, ry + cr], fill=CARD_BG, outline=CARD_BORDER, width=border_w)
    draw_icon_on(draw, ICON_BATTERY, 306, 260, 16, PRIMARY_WHITE, dot_ratio=0.86)
    draw_dot_text_on(draw, "BAT %", 279, 333, 54, 10, MUTED_GRAY, dot_ratio=0.80, char_gap_cols=1.0, align="center")

    # Bottom Health Pill: x=117..337, y=368..410 (220x42, r=21)
    draw.rounded_rectangle(
        [117 * SS, 368 * SS, 337 * SS, 410 * SS],
        radius=21 * SS,
        fill=CARD_BG,
        outline=CARD_BORDER,
        width=border_w,
    )
    # Center divider at x=227, y=377..401
    draw.line([227 * SS, 377 * SS, 227 * SS, 401 * SS], fill=(54, 57, 64, 255), width=max(1, round(1.2 * SS)))

    # Left heart icon + BPM micro-label
    draw_icon_on(draw, ICON_HEART, 136, 389, 13, CMF_ORANGE, dot_ratio=0.86)
    draw_dot_text_on(draw, "BPM", 197, 385, 22, 8, MUTED_GRAY, dot_ratio=0.80, char_gap_cols=0.9, align="left")

    # Right flame icon + CAL micro-label
    draw_icon_on(draw, ICON_FLAME, 241, 389, 14, CMF_ORANGE, dot_ratio=0.86)
    draw_dot_text_on(draw, "CAL", 304, 385, 22, 8, MUTED_GRAY, dot_ratio=0.80, char_gap_cols=0.9, align="left")

    out = finalize_ss(img, WATCH_SIZE, WATCH_SIZE)
    out.save(path, "PNG")


def generate_aod_bg(path: str) -> None:
    img = new_ss_image(WATCH_SIZE, WATCH_SIZE, TRANSPARENT)
    draw = ImageDraw.Draw(img)
    c = WATCH_CENTER * SS
    r = WATCH_RADIUS * SS

    draw.ellipse([c - r, c - r, c + r, c + r], fill=OLED_BLACK)

    # Subtle hairline circle at r=216
    hr = 216 * SS
    draw.ellipse([c - hr, c - hr, c + hr, c + hr], outline=AOD_RING, width=max(1, round(1.2 * SS)))

    # Single CMF orange accent dot at 12 o'clock
    dx = c
    dy = (WATCH_CENTER - 216.0) * SS
    dr = 3.2 * SS
    draw.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=CMF_ORANGE)

    finalize_ss(img, WATCH_SIZE, WATCH_SIZE).save(path, "PNG")


def generate_colon_sprite(path: str, width: int = 16, height: int = 72, color=CMF_ORANGE, dot_r: float = 5.4) -> None:
    img = new_ss_image(width, height)
    draw = ImageDraw.Draw(img)
    cx = width * 0.5 * SS
    r = dot_r * SS
    for cy_f in (height * 0.31, height * 0.69):
        cy = cy_f * SS
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    finalize_ss(img, width, height).save(path, "PNG")


def generate_chg_sprites(images_dir: str) -> None:
    # chg_off.png: 16x18 subtle CMF orange status dot
    off_img = new_ss_image(16, 18)
    od = ImageDraw.Draw(off_img)
    cx, cy, r = 8 * SS, 9 * SS, 3.0 * SS
    od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CMF_ORANGE)
    # Faint outer halo ring for industrial feel
    hr = 5.2 * SS
    od.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], outline=(255, 77, 0, 95), width=max(1, round(1.0 * SS)))
    finalize_ss(off_img, 16, 18).save(os.path.join(images_dir, "chg_off.png"), "PNG")

    # chg_on.png: 16x18 CMF orange charging bolt
    on_img = new_ss_image(16, 18)
    ond = ImageDraw.Draw(on_img)
    draw_icon_on(ond, ICON_BOLT, 8, 9, 14, CMF_ORANGE, dot_ratio=0.88)
    finalize_ss(on_img, 16, 18).save(os.path.join(images_dir, "chg_on.png"), "PNG")


def generate_digit_set(
    images_dir: str,
    prefix: str,
    width: int,
    height: int,
    color: tuple[int, int, int, int],
    dot_ratio: float = 0.78,
    pad_x: float = 0.0,
    pad_y: float = 0.0,
    ghost_color: tuple[int, int, int, int] | None = None,
) -> str:
    names = []
    for d in range(10):
        fname = f"{prefix}_{d}.png"
        sprite = render_dot_glyph(
            str(d), width, height, color, dot_ratio=dot_ratio, pad_x=pad_x, pad_y=pad_y, ghost_color=ghost_color
        )
        sprite.save(os.path.join(images_dir, fname), "PNG")
        names.append(fname)
    # 11th item required by Gen1 EasyFace Compiler.exe (negative/dash sign)
    neg_fname = f"{prefix}_neg.png"
    neg_sprite = render_dot_glyph(
        "-", width, height, color, dot_ratio=dot_ratio, pad_x=pad_x, pad_y=pad_y, ghost_color=ghost_color
    )
    neg_sprite.save(os.path.join(images_dir, neg_fname), "PNG")
    names.append(neg_fname)
    return "|".join(names)


def make_widget_image(name: str, bitmap: str, x: int, y: int, w: int, h: int) -> dict[str, str]:
    return {
        "Shape": "30",
        "Name": name,
        "Bitmap": bitmap,
        "X": str(x),
        "Y": str(y),
        "Width": str(w),
        "Height": str(h),
        "Alpha": "255",
        "Visible_Src": "0",
    }


def make_widget_imagelist(
    name: str,
    bitmap_list: str,
    x: int,
    y: int,
    w: int,
    h: int,
    index_src: str,
    default_index: int = 0,
) -> dict[str, str]:
    return {
        "Shape": "31",
        "Name": name,
        "BitmapList": bitmap_list,
        "X": str(x),
        "Y": str(y),
        "Width": str(w),
        "Height": str(h),
        "Alpha": "255",
        "Alignment": "0",
        "DefaultIndex": str(default_index),
        "Index_Src": str(index_src),
        "Spacing": "0",
        "Blanking": "0",
        "Visible_Src": "0",
    }


def make_widget_num(
    name: str,
    bitmap_list: str,
    x: int,
    y: int,
    w: int,
    h: int,
    value_src: str,
    digits: int,
    alignment: int,
    spacing: int,
    blanking: int,
) -> dict[str, str]:
    return {
        "Shape": "32",
        "Name": name,
        "BitmapList": bitmap_list,
        "X": str(x),
        "Y": str(y),
        "Width": str(w),
        "Height": str(h),
        "Alpha": "255",
        "Visible_Src": "0",
        "Digits": str(digits),
        "Alignment": str(alignment),
        "Value_Src": str(value_src),
        "Spacing": str(spacing),
        "Blanking": str(blanking),
    }


def make_widget_arc(
    name: str,
    x: int,
    y: int,
    size: int,
    radius: int,
    line_width: int,
    start_angle: int,
    end_angle: int,
    range_val_src: str,
    bg_img: str,
    fg_img: str,
) -> dict[str, str]:
    center = size // 2
    return {
        "Shape": "42",
        "Name": name,
        "X": str(x),
        "Y": str(y),
        "Width": str(size),
        "Height": str(size),
        "Alpha": "255",
        "Visible_Src": "0",
        "Rotate_xc": str(center),
        "Rotate_yc": str(center),
        "Radius": str(radius),
        "Line_Width": str(line_width),
        "Butt_cap_ending_style_En": "0",
        "StartAngle": str(start_angle),
        "EndAngle": str(end_angle),
        "Range_Min": "0",
        "Range_Max": "100",
        "Range_MinStep": "0",
        "Range_Step": "0",
        "Background_ImageName": bg_img,
        "Foreground_ImageName": fg_img,
        "Range_Max_Src": "0",
        "Range_Val_Src": str(range_val_src),
    }


def write_fprj(path: str, title: str, widgets: list[dict[str, str]]) -> None:
    root = ET.Element("FaceProject", {"DeviceType": DEVICE_TYPE, "Id": WATCHFACE_ID})
    screen = ET.SubElement(root, "Screen", {"Title": title, "Bitmap": "preview.png"})
    for attrs in widgets:
        ET.SubElement(screen, "Widget", attrs)
    raw = ET.tostring(root, encoding="utf-8")
    pretty = minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8")
    with open(path, "wb") as f:
        f.write(pretty)


def render_preview_from_widgets(
    images_dir: str,
    widgets: list[dict[str, str]],
    sample_values: dict[str, int],
    out_path: str,
) -> Image.Image:
    """Composite a 454x454 preview image using the exact widget definitions, then save 246x246 preview.png."""
    canvas = Image.new("RGBA", (WATCH_SIZE, WATCH_SIZE), TRANSPARENT)

    for w in widgets:
        shape = w["Shape"]
        wx = int(w["X"])
        wy = int(w["Y"])
        ww = int(w["Width"])
        wh = int(w["Height"])

        if shape == "30":
            sprite = Image.open(os.path.join(images_dir, w["Bitmap"])).convert("RGBA")
            canvas.alpha_composite(sprite, (wx, wy))
        elif shape == "31":
            mapping: dict[int, str] = {}
            for entry in w["BitmapList"].split("|"):
                idx_part, fname = entry.split(":", 1)
                idx = int(idx_part.strip("()"))
                mapping[idx] = fname
            val = sample_values.get(w["Index_Src"], int(w["DefaultIndex"]))
            fname = mapping.get(val, mapping[int(w["DefaultIndex"])])
            sprite = Image.open(os.path.join(images_dir, fname)).convert("RGBA")
            canvas.alpha_composite(sprite, (wx, wy))
        elif shape == "32":
            sprites = [Image.open(os.path.join(images_dir, fn)).convert("RGBA") for fn in w["BitmapList"].split("|")]
            val = max(0, int(sample_values.get(w["Value_Src"], 0)))
            digits = int(w["Digits"])
            spacing = int(w["Spacing"])
            align = int(w["Alignment"])
            blanking = int(w["Blanking"])
            text = str(val).zfill(digits) if blanking == 0 else str(val)[-digits:]
            dw, dh = sprites[0].size
            total_w = len(text) * dw + max(0, len(text) - 1) * spacing
            if align == 0:
                start_x = wx
            elif align == 1:
                start_x = wx + (ww - total_w) // 2
            else:
                start_x = wx + (ww - total_w)
            cur_x = start_x
            for ch in text:
                canvas.alpha_composite(sprites[int(ch)], (cur_x, wy))
                cur_x += dw + spacing
        elif shape == "42":
            bg_img = Image.open(os.path.join(images_dir, w["Background_ImageName"])).convert("RGBA")
            canvas.alpha_composite(bg_img, (wx, wy))
            pct = max(0.0, min(100.0, float(sample_values.get(w["Range_Val_Src"], 0))))
            if pct > 0:
                fg_full = Image.open(os.path.join(images_dir, w["Foreground_ImageName"])).convert("RGBA")
                start_a = float(w["StartAngle"])
                end_a = float(w["EndAngle"])
                sweep_end = start_a + (end_a - start_a) * (pct / 100.0)
                mask_ss = new_ss_image(ww, wh, TRANSPARENT)
                draw_arc_ss(
                    mask_ss,
                    float(w["Rotate_xc"]),
                    float(w["Rotate_yc"]),
                    float(w["Radius"]),
                    float(w["Line_Width"]) + 4.0,
                    start_a,
                    sweep_end,
                    (255, 255, 255, 255),
                    round_caps=False,
                )
                # Also draw crisp rounded start/end caps matching actual foreground color
                color_sample = CMF_ORANGE if "steps" in w["Name"] else PRIMARY_WHITE
                fg_arc = new_ss_image(ww, wh, TRANSPARENT)
                draw_arc_ss(
                    fg_arc,
                    float(w["Rotate_xc"]),
                    float(w["Rotate_yc"]),
                    float(w["Radius"]),
                    float(w["Line_Width"]),
                    start_a,
                    sweep_end,
                    color_sample,
                    round_caps=(w["Butt_cap_ending_style_En"] == "0"),
                )
                canvas.alpha_composite(finalize_ss(fg_arc, ww, wh), (wx, wy))

    masked = apply_circle_mask(canvas, WATCH_RADIUS)
    preview = masked.resize((PREVIEW_SIZE, PREVIEW_SIZE), Image.Resampling.LANCZOS)
    preview.save(out_path, "PNG")
    return masked


def build_project() -> None:
    if os.path.exists(PROJECT_DIR):
        shutil.rmtree(PROJECT_DIR)
    for d in (IMAGES_DIR, OUTPUT_DIR, AOD_IMAGES_DIR, AOD_OUTPUT_DIR):
        os.makedirs(d, exist_ok=True)

    # 1. Normal background & static elements
    generate_bg_dial(os.path.join(IMAGES_DIR, "bg_dial.png"))
    generate_chg_sprites(IMAGES_DIR)
    generate_colon_sprite(os.path.join(IMAGES_DIR, "time_colon.png"), 16, 72, CMF_ORANGE, dot_r=5.2)

    # 2. Weekday & month ImageList sprites
    wk_entries = []
    for idx, label in enumerate(WEEKDAYS):
        fn = f"wk_{idx}.png"
        render_dot_text_sprite(label, 56, 16, CMF_ORANGE, dot_ratio=0.82, char_gap_cols=1.0).save(
            os.path.join(IMAGES_DIR, fn), "PNG"
        )
        wk_entries.append(f"({idx}):{fn}")
    wk_bitmap_list = "|".join(wk_entries)

    mon_entries = []
    for idx, label in enumerate(MONTHS, start=1):
        fn = f"mon_{idx:02d}.png"
        render_dot_text_sprite(label, 56, 16, MONTH_GRAY, dot_ratio=0.80, char_gap_cols=1.0).save(
            os.path.join(IMAGES_DIR, fn), "PNG"
        )
        mon_entries.append(f"({idx}):{fn}")
    mon_bitmap_list = "|".join(mon_entries)

    # 3. Digital number sprite sets
    date_list = generate_digit_set(IMAGES_DIR, "date", 12, 16, PRIMARY_WHITE, dot_ratio=0.80, pad_x=0.4, pad_y=0.4)
    time_list = generate_digit_set(
        IMAGES_DIR, "time", 52, 72, PRIMARY_WHITE, dot_ratio=0.80, pad_x=1.0, pad_y=1.0
    )
    sec_list = generate_digit_set(IMAGES_DIR, "sec", 18, 26, CMF_ORANGE, dot_ratio=0.80, pad_x=0.4, pad_y=0.5)
    stat_list = generate_digit_set(IMAGES_DIR, "stat", 12, 20, PRIMARY_WHITE, dot_ratio=0.80, pad_x=0.3, pad_y=0.8)
    batt_list = generate_digit_set(IMAGES_DIR, "batt", 16, 24, PRIMARY_WHITE, dot_ratio=0.80, pad_x=0.4, pad_y=0.6)
    mini_list = generate_digit_set(IMAGES_DIR, "mini", 12, 18, PRIMARY_WHITE, dot_ratio=0.80, pad_x=0.3, pad_y=0.6)
    mini2_list = generate_digit_set(IMAGES_DIR, "mini2", 11, 18, PRIMARY_WHITE, dot_ratio=0.80, pad_x=0.25, pad_y=0.6)

    # 4. Progress arc sprites (132x132, r=54, width=10, -135..135 deg)
    generate_arc_sprite(os.path.join(IMAGES_DIR, "arc_steps_bg.png"), 132, 54, 10, ARC_TRACK)
    generate_arc_sprite(os.path.join(IMAGES_DIR, "arc_steps_fg.png"), 132, 54, 10, CMF_ORANGE)
    generate_arc_sprite(os.path.join(IMAGES_DIR, "arc_batt_bg.png"), 132, 54, 10, ARC_TRACK)
    generate_arc_sprite(os.path.join(IMAGES_DIR, "arc_batt_fg.png"), 132, 54, 10, PRIMARY_WHITE)

    # 5. Normal screen widgets (exact z-order from plan)
    normal_widgets = [
        make_widget_image("bg_dial", "bg_dial.png", 0, 0, 454, 454),
        make_widget_imagelist("chg_status", "(0):chg_off.png|(1):chg_on.png", 137, 54, 16, 18, "19", default_index=0),
        make_widget_imagelist("weekday_img", wk_bitmap_list, 158, 55, 56, 16, "12", default_index=4),
        make_widget_imagelist("month_img", mon_bitmap_list, 229, 55, 56, 16, "13", default_index=12),
        make_widget_num("day_num", date_list, 291, 55, 26, 16, "11", digits=2, alignment=0, spacing=2, blanking=0),
        make_widget_num("hour_num", time_list, 68, 126, 110, 72, "8", digits=2, alignment=2, spacing=6, blanking=0),
        make_widget_image("time_colon", "time_colon.png", 184, 126, 16, 72),
        make_widget_num("min_num", time_list, 206, 126, 110, 72, "9", digits=2, alignment=0, spacing=6, blanking=0),
        make_widget_num("sec_num", sec_list, 342, 156, 39, 26, "10", digits=2, alignment=1, spacing=3, blanking=0),
        make_widget_arc("steps_arc", 82, 228, 132, 54, 10, -135, 135, "31", "arc_steps_bg.png", "arc_steps_fg.png"),
        make_widget_num("steps_num", stat_list, 114, 284, 68, 20, "23", digits=5, alignment=1, spacing=2, blanking=1),
        make_widget_arc("batt_arc", 240, 228, 132, 54, 10, -135, 135, "20", "arc_batt_bg.png", "arc_batt_fg.png"),
        make_widget_num("batt_num", batt_list, 280, 282, 52, 24, "20", digits=3, alignment=1, spacing=2, blanking=1),
        make_widget_num("hr_num", mini_list, 152, 380, 40, 18, "21", digits=3, alignment=1, spacing=2, blanking=1),
        make_widget_num("cal_num", mini2_list, 253, 380, 47, 18, "25", digits=4, alignment=1, spacing=1, blanking=1),
    ]

    normal_fprj = os.path.join(PROJECT_DIR, f"{PROJECT_NAME}.fprj")
    write_fprj(normal_fprj, "CMF Modular", normal_widgets)

    # Normal preview.png (10:09:42, THU DEC 31, 7840 steps / 78%, 86% batt, 72 BPM, 385 CAL)
    sample_normal = {
        "8": 10,
        "9": 9,
        "10": 42,
        "11": 31,
        "12": 4,
        "13": 12,
        "19": 0,
        "20": 86,
        "21": 72,
        "23": 7840,
        "25": 385,
        "31": 78,
    }
    render_preview_from_widgets(IMAGES_DIR, normal_widgets, sample_normal, os.path.join(IMAGES_DIR, "preview.png"))

    # 6. AOD assets (<8% lit OLED pixels)
    generate_aod_bg(os.path.join(AOD_IMAGES_DIR, "aod_bg.png"))
    generate_colon_sprite(os.path.join(AOD_IMAGES_DIR, "aod_colon.png"), 16, 72, CMF_ORANGE, dot_r=4.2)
    aod_time_list = generate_digit_set(
        AOD_IMAGES_DIR, "aod_time", 52, 72, AOD_TIME, dot_ratio=0.58, pad_x=1.0, pad_y=1.0
    )
    aod_wk_entries = []
    for idx, label in enumerate(WEEKDAYS):
        fn = f"aod_wk_{idx}.png"
        render_dot_text_sprite(label, 56, 16, AOD_WEEK, dot_ratio=0.72, char_gap_cols=1.0).save(
            os.path.join(AOD_IMAGES_DIR, fn), "PNG"
        )
        aod_wk_entries.append(f"({idx}):{fn}")
    aod_wk_list = "|".join(aod_wk_entries)
    aod_day_list = generate_digit_set(
        AOD_IMAGES_DIR, "aod_day", 12, 16, AOD_DAY, dot_ratio=0.72, pad_x=0.4, pad_y=0.4
    )

    aod_widgets = [
        make_widget_image("aod_bg", "aod_bg.png", 0, 0, 454, 454),
        make_widget_num("aod_hour", aod_time_list, 99, 170, 110, 72, "8", digits=2, alignment=2, spacing=6, blanking=0),
        make_widget_image("aod_colon", "aod_colon.png", 219, 170, 16, 72),
        make_widget_num("aod_min", aod_time_list, 245, 170, 110, 72, "9", digits=2, alignment=0, spacing=6, blanking=0),
        make_widget_imagelist("aod_week", aod_wk_list, 181, 266, 56, 16, "12", default_index=4),
        make_widget_num("aod_day", aod_day_list, 247, 266, 26, 16, "11", digits=2, alignment=0, spacing=2, blanking=0),
    ]

    aod_fprj = os.path.join(AOD_DIR, "AOD.fprj")
    write_fprj(aod_fprj, "CMF Modular AOD", aod_widgets)
    render_preview_from_widgets(AOD_IMAGES_DIR, aod_widgets, sample_normal, os.path.join(AOD_IMAGES_DIR, "preview.png"))

    # 7. Create downloadable zip archive with CMF_Nothing_Modular/ at root
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root_dir, dirs, files in os.walk(PROJECT_DIR):
            dirs.sort()
            files.sort()
            rel_dir = os.path.relpath(root_dir, BASE_DIR)
            if not files and not dirs:
                # Preserve empty directories like output/
                zf.writestr(rel_dir.replace(os.sep, "/") + "/", "")
            for fname in files:
                full_path = os.path.join(root_dir, fname)
                arcname = os.path.relpath(full_path, BASE_DIR).replace(os.sep, "/")
                zf.write(full_path, arcname)

    normal_pngs = sorted(f for f in os.listdir(IMAGES_DIR) if f.endswith(".png"))
    aod_pngs = sorted(f for f in os.listdir(AOD_IMAGES_DIR) if f.endswith(".png"))
    zip_bytes = os.path.getsize(ZIP_PATH)
    print(f"Generated project: {PROJECT_DIR}")
    print(f"  Normal FPRJ : {normal_fprj} ({len(normal_widgets)} widgets, {len(normal_pngs)} PNGs)")
    print(f"  AOD FPRJ    : {aod_fprj} ({len(aod_widgets)} widgets, {len(aod_pngs)} PNGs)")
    print(f"  Zip archive : {ZIP_PATH} ({zip_bytes / 1024:.1f} KB)")


if __name__ == "__main__":
    build_project()
