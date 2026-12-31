#!/usr/bin/env python3
"""Independent XML-driven validator and visual composite verifier for Xiaomi Watch Color Sport .fprj."""

from __future__ import annotations

import math
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

BASE_DIR = "/home/antigravity/cmf-watch-face"
PROJECT_DIR = os.path.join(BASE_DIR, "CMF_Nothing_Modular")
NORMAL_FPRJ = os.path.join(PROJECT_DIR, "CMF_Nothing_Modular.fprj")
AOD_FPRJ = os.path.join(PROJECT_DIR, "AOD", "AOD.fprj")
ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/d536d284-22a7-48df-8cd6-9773ad151e45"

WATCH_SIZE = 454
WATCH_CENTER = 227
WATCH_RADIUS = 227
PREVIEW_SIZE = 246
MAX_ASSET_BYTES = 2 * 1024 * 1024
SS = 4

# Official xiaomi_color_sport data source IDs used by Mi Create
VALID_COLOR_SPORT_SOURCES = {
    "0", "1", "2", "3", "4", "5", "6",
    "8", "9", "10", "11", "12", "13", "14",
    "15", "16", "17", "19", "20", "21", "22",
    "23", "24", "25", "26", "27", "28", "29",
    "30", "31", "32", "33", "34", "35", "36",
    "37", "39", "40", "41",
}

LOWER_ASCII_RE = re.compile(r"^[a-z0-9_]+\.png$")


def draw_arc_layer(
    size: int,
    cx: float,
    cy: float,
    radius: float,
    line_width: float,
    start_cw12: float,
    end_cw12: float,
    color: tuple[int, int, int, int],
    round_caps: bool,
) -> Image.Image:
    img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    if end_cw12 <= start_cw12:
        return img.resize((size, size), Image.Resampling.LANCZOS)
    ld = ImageDraw.Draw(img)
    sp = start_cw12 - 90.0
    ep = end_cw12 - 90.0
    ro = (radius + line_width * 0.5) * SS
    ri = (radius - line_width * 0.5) * SS
    cxs, cys = cx * SS, cy * SS
    ld.pieslice([cxs - ro, cys - ro, cxs + ro, cys + ro], sp, ep, fill=color)
    ld.ellipse([cxs - ri, cys - ri, cxs + ri, cys + ri], fill=(0, 0, 0, 0))
    if round_caps:
        cr = line_width * 0.5 * SS
        mr = radius * SS
        for deg in (sp, ep):
            rad = math.radians(deg)
            px = cxs + mr * math.cos(rad)
            py = cys + mr * math.sin(rad)
            ld.ellipse([px - cr, py - cr, px + cr, py + cr], fill=color)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def check_file(images_dir: str, fname: str, errors: list[str], label: str) -> Image.Image | None:
    if not LOWER_ASCII_RE.match(fname):
        errors.append(f"[{label}] Invalid filename (must be lowercase ASCII + underscores): {fname}")
    fpath = os.path.join(images_dir, fname)
    if not os.path.isfile(fpath):
        errors.append(f"[{label}] Missing PNG asset: {fpath}")
        return None
    if os.path.getsize(fpath) == 0:
        errors.append(f"[{label}] Empty PNG asset: {fpath}")
        return None
    img = Image.open(fpath)
    if img.format != "PNG" or img.mode != "RGBA":
        errors.append(f"[{label}] Asset {fname} must be RGBA PNG (got format={img.format}, mode={img.mode})")
    return img.convert("RGBA")


def validate_and_render(
    fprj_path: str,
    label: str,
    sample_values: dict[str, int],
    out_png: str | None = None,
) -> tuple[list[str], int, Image.Image]:
    errors: list[str] = []
    project_dir = os.path.dirname(fprj_path)
    images_dir = os.path.join(project_dir, "images")

    if not os.path.isfile(fprj_path):
        return [f"[{label}] Missing .fprj file: {fprj_path}"], 0, Image.new("RGBA", (WATCH_SIZE, WATCH_SIZE))

    tree = ET.parse(fprj_path)
    root = tree.getroot()
    if root.tag != "FaceProject":
        errors.append(f"[{label}] Root tag must be FaceProject, got {root.tag}")
    if root.attrib.get("DeviceType") != "1":
        errors.append(f"[{label}] DeviceType must be '1', got {root.attrib.get('DeviceType')!r}")
    wf_id = root.attrib.get("Id", "")
    if not (wf_id.isdigit() and len(wf_id) == 9):
        errors.append(f"[{label}] Id must be 9-digit number, got {wf_id!r}")

    screen = root.find("Screen")
    if screen is None:
        errors.append(f"[{label}] Missing <Screen> element")
        return errors, 0, Image.new("RGBA", (WATCH_SIZE, WATCH_SIZE))

    preview_name = screen.attrib.get("Bitmap", "")
    prev_img = check_file(images_dir, preview_name, errors, f"{label}:preview")
    if prev_img is not None and prev_img.size != (PREVIEW_SIZE, PREVIEW_SIZE):
        errors.append(f"[{label}] preview.png must be {PREVIEW_SIZE}x{PREVIEW_SIZE}, got {prev_img.size}")

    # Compute total uncompressed asset size in images/
    total_bytes = sum(
        os.path.getsize(os.path.join(images_dir, f))
        for f in os.listdir(images_dir)
        if os.path.isfile(os.path.join(images_dir, f))
    )

    widgets = screen.findall("Widget")
    if not widgets:
        errors.append(f"[{label}] No <Widget> elements found")

    seen_names: set[str] = set()
    canvas = Image.new("RGBA", (WATCH_SIZE, WATCH_SIZE), (0, 0, 0, 0))

    for w in widgets:
        a = w.attrib
        name = a.get("Name", "")
        shape = a.get("Shape", "")
        wlabel = f"{label}:{name}"

        if not name or name in seen_names:
            errors.append(f"[{wlabel}] Duplicate or empty widget Name")
        seen_names.add(name)

        if a.get("Alpha") != "255" or a.get("Visible_Src") != "0":
            errors.append(f"[{wlabel}] Expected Alpha='255' and Visible_Src='0'")

        try:
            wx, wy, ww, wh = int(a["X"]), int(a["Y"]), int(a["Width"]), int(a["Height"])
        except Exception as exc:
            errors.append(f"[{wlabel}] Bad geometry attributes: {exc}")
            continue

        # Check circular bounds for non-full-screen widgets
        if not (wx == 0 and wy == 0 and ww == WATCH_SIZE and wh == WATCH_SIZE):
            for cx, cy in ((wx, wy), (wx + ww, wy), (wx, wy + wh), (wx + ww, wy + wh)):
                dist = math.hypot(cx - WATCH_CENTER, cy - WATCH_CENTER)
                if dist > WATCH_RADIUS:
                    errors.append(
                        f"[{wlabel}] Corner ({cx},{cy}) outside circle r={WATCH_RADIUS} (dist={dist:.1f})"
                    )
            if wx < 0 or wy < 0 or wx + ww > WATCH_SIZE or wy + wh > WATCH_SIZE:
                errors.append(f"[{wlabel}] Box ({wx},{wy},{ww},{wh}) exceeds 454x454 bounds")

        if shape == "30":
            bmp = a.get("Bitmap", "")
            img = check_file(images_dir, bmp, errors, wlabel)
            if img is not None:
                if img.size != (ww, wh):
                    errors.append(f"[{wlabel}] {bmp} size {img.size} != declared ({ww},{wh})")
                canvas.alpha_composite(img, (wx, wy))

        elif shape == "31":
            if "Value_Src" in a:
                errors.append(f"[{wlabel}] Shape=31 must use Index_Src, NOT Value_Src")
            idx_src = a.get("Index_Src", "")
            if idx_src not in VALID_COLOR_SPORT_SOURCES or idx_src == "0":
                errors.append(f"[{wlabel}] Invalid Index_Src: {idx_src!r}")
            raw_list = a.get("BitmapList", "")
            entries = raw_list.split("|") if raw_list else []
            if not entries:
                errors.append(f"[{wlabel}] Empty BitmapList")
            mapping: dict[int, Image.Image] = {}
            for entry in entries:
                m = re.match(r"^\((\d+)\):([a-z0-9_]+\.png)$", entry)
                if not m:
                    errors.append(f"[{wlabel}] BitmapList entry must match (i):file.png, got {entry!r}")
                    continue
                idx = int(m.group(1))
                fn = m.group(2)
                img = check_file(images_dir, fn, errors, wlabel)
                if img is not None:
                    if img.size != (ww, wh):
                        errors.append(f"[{wlabel}] {fn} size {img.size} != declared ({ww},{wh})")
                    mapping[idx] = img
            def_idx = int(a.get("DefaultIndex", "0"))
            val = sample_values.get(idx_src, def_idx)
            chosen = mapping.get(val, mapping.get(def_idx))
            if chosen is not None:
                canvas.alpha_composite(chosen, (wx, wy))

        elif shape == "32":
            if "Index_Src" in a:
                errors.append(f"[{wlabel}] Shape=32 must use Value_Src, NOT Index_Src")
            val_src = a.get("Value_Src", "")
            if val_src not in VALID_COLOR_SPORT_SOURCES or val_src == "0":
                errors.append(f"[{wlabel}] Invalid Value_Src: {val_src!r}")
            raw_list = a.get("BitmapList", "")
            entries = raw_list.split("|") if raw_list else []
            if len(entries) != 11:
                errors.append(f"[{wlabel}] Shape=32 BitmapList must have 11 sprites (0-9 + neg), got {len(entries)}")
            sprites: list[Image.Image] = []
            for entry in entries:
                if ":" in entry or "(" in entry:
                    errors.append(f"[{wlabel}] Shape=32 BitmapList must NOT have (i): prefix, got {entry!r}")
                img = check_file(images_dir, entry, errors, wlabel)
                if img is not None:
                    sprites.append(img)
            if len(sprites) == 11:
                dw, dh = sprites[0].size
                digits = int(a.get("Digits", "1"))
                spacing = int(a.get("Spacing", "0"))
                align = int(a.get("Alignment", "0"))
                blanking = int(a.get("Blanking", "0"))
                expected_w = digits * dw + max(0, digits - 1) * spacing
                if ww != expected_w or wh != dh:
                    errors.append(
                        f"[{wlabel}] Declared ({ww},{wh}) != expected ({expected_w},{dh}) for {digits} digits"
                    )
                val = max(0, int(sample_values.get(val_src, 0)))
                text = str(val).zfill(digits) if blanking == 0 else str(val)[-digits:]
                total_w = len(text) * dw + max(0, len(text) - 1) * spacing
                if align == 0:
                    sx = wx
                elif align == 1:
                    sx = wx + (ww - total_w) // 2
                elif align == 2:
                    sx = wx + (ww - total_w)
                else:
                    errors.append(f"[{wlabel}] Invalid Alignment: {align}")
                    sx = wx
                cx = sx
                for ch in text:
                    canvas.alpha_composite(sprites[int(ch)], (cx, wy))
                    cx += dw + spacing

        elif shape == "42":
            rv_src = a.get("Range_Val_Src", "")
            if rv_src not in VALID_COLOR_SPORT_SOURCES or rv_src == "0":
                errors.append(f"[{wlabel}] Invalid Range_Val_Src: {rv_src!r}")
            rxc = int(a.get("Rotate_xc", "-1"))
            ryc = int(a.get("Rotate_yc", "-1"))
            if rxc != ww // 2 or ryc != wh // 2:
                errors.append(f"[{wlabel}] Rotate center ({rxc},{ryc}) != ({ww//2},{wh//2})")
            rad = int(a.get("Radius", "0"))
            lw = int(a.get("Line_Width", "0"))
            if rad <= 0 or lw <= 0 or rad + lw / 2 > ww / 2:
                errors.append(f"[{wlabel}] Arc radius/width ({rad},{lw}) overflows box {ww}")
            bg_name = a.get("Background_ImageName", "")
            fg_name = a.get("Foreground_ImageName", "")
            bg_img = check_file(images_dir, bg_name, errors, wlabel)
            fg_img = check_file(images_dir, fg_name, errors, wlabel)
            if bg_img is not None and bg_img.size != (ww, wh):
                errors.append(f"[{wlabel}] BG {bg_name} size {bg_img.size} != ({ww},{wh})")
            if fg_img is not None and fg_img.size != (ww, wh):
                errors.append(f"[{wlabel}] FG {fg_name} size {fg_img.size} != ({ww},{wh})")
            if bg_img is not None:
                canvas.alpha_composite(bg_img, (wx, wy))
            pct = max(0.0, min(100.0, float(sample_values.get(rv_src, 0))))
            if fg_img is not None and pct > 0:
                sa = float(a.get("StartAngle", "-135"))
                ea = float(a.get("EndAngle", "135"))
                sweep_end = sa + (ea - sa) * (pct / 100.0)
                # Sample average opaque RGB from fg_img for accurate color verification
                rgb_sum = [0, 0, 0]
                cnt = 0
                for px_r, px_g, px_b, px_a in fg_img.get_flattened_data():
                    if px_a > 240:
                        rgb_sum[0] += px_r
                        rgb_sum[1] += px_g
                        rgb_sum[2] += px_b
                        cnt += 1
                col = (rgb_sum[0] // cnt, rgb_sum[1] // cnt, rgb_sum[2] // cnt, 255) if cnt else (255, 77, 0, 255)
                arc_img = draw_arc_layer(
                    ww, rxc, ryc, rad, lw, sa, sweep_end, col, a.get("Butt_cap_ending_style_En") == "0"
                )
                canvas.alpha_composite(arc_img, (wx, wy))
        else:
            errors.append(f"[{wlabel}] Unsupported/unexpected Shape: {shape!r}")

    # Clip composite to round watch screen for realistic visual inspection
    mask_ss = Image.new("L", (WATCH_SIZE * SS, WATCH_SIZE * SS), 0)
    md = ImageDraw.Draw(mask_ss)
    md.ellipse([0, 0, WATCH_SIZE * SS, WATCH_SIZE * SS], fill=255)
    mask = mask_ss.resize((WATCH_SIZE, WATCH_SIZE), Image.Resampling.LANCZOS)
    final = Image.new("RGBA", (WATCH_SIZE, WATCH_SIZE), (0, 0, 0, 0))
    final.paste(canvas, (0, 0), mask)

    if out_png:
        final.save(out_png, "PNG")

    return errors, total_bytes, final


def compute_lit_ratio(img: Image.Image) -> float:
    """Percentage of circular watch pixels with any luminance > 15 (OLED lit ratio)."""
    total = 0
    lit = 0
    px = img.load()
    for y in range(WATCH_SIZE):
        for x in range(WATCH_SIZE):
            if math.hypot(x - WATCH_CENTER, y - WATCH_CENTER) <= WATCH_RADIUS:
                total += 1
                r, g, b, a = px[x, y]
                if a > 20 and max(r, g, b) > 15:
                    lit += 1
    return (lit / total) * 100.0 if total else 0.0


def main() -> int:
    normal_vals = {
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
    stress_vals = {
        "8": 23,
        "9": 59,
        "10": 58,
        "11": 28,
        "12": 3,   # WED (widest letters)
        "13": 9,   # SEP
        "19": 1,   # charging bolt
        "20": 100, # 100% battery
        "21": 184, # 3-digit BPM
        "23": 12480, # 5-digit steps
        "25": 1240,  # 4-digit calories
        "31": 100,   # full arc
    }

    normal_out = os.path.join(BASE_DIR, "normal_render.png")
    aod_out = os.path.join(BASE_DIR, "aod_render.png")
    stress_out = os.path.join(BASE_DIR, "stress_render.png")

    errs_n, bytes_n, _ = validate_and_render(NORMAL_FPRJ, "NORMAL", normal_vals, normal_out)
    errs_a, bytes_a, aod_img = validate_and_render(AOD_FPRJ, "AOD", normal_vals, aod_out)
    errs_s, _, _ = validate_and_render(NORMAL_FPRJ, "STRESS", stress_vals, stress_out)

    all_errors = errs_n + errs_a + errs_s
    total_bytes = bytes_n + bytes_a
    if total_bytes > MAX_ASSET_BYTES:
        all_errors.append(f"Total uncompressed PNG size {total_bytes} exceeds {MAX_ASSET_BYTES} bytes")

    aod_lit_pct = compute_lit_ratio(aod_img)
    if aod_lit_pct >= 8.0:
        all_errors.append(f"AOD lit pixel ratio {aod_lit_pct:.2f}% exceeds 8.0% OLED safety target")

    # Copy renders to artifact directory for inspection
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    for src in (normal_out, aod_out, stress_out):
        shutil.copy2(src, os.path.join(ARTIFACT_DIR, os.path.basename(src)))

    print(f"Normal asset size : {bytes_n / 1024:.1f} KB")
    print(f"AOD asset size    : {bytes_a / 1024:.1f} KB")
    print(f"Total asset size  : {total_bytes / 1024:.1f} KB (limit {MAX_ASSET_BYTES / 1024:.0f} KB)")
    print(f"AOD lit OLED ratio: {aod_lit_pct:.2f}% (target < 8.0%)")
    print(f"Renders written   : {normal_out}, {aod_out}, {stress_out}")

    if all_errors:
        print(f"\nFAILED ({len(all_errors)} errors):")
        for e in all_errors:
            print(f"  - {e}")
        return 1

    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
