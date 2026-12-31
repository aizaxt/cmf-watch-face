#!/usr/bin/env python3
"""Inspect compiled .face header (FaceFile V1/V2/V3), stage dist/ artifacts, and write BUILD_REPORT.md."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import struct
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from pack_mwz import build_mwz, verify_mwz

TARGET_ID = b"167892041"
OUTPUT_DIR = os.path.join("CMF_Nothing_Modular", "output")
PREFERRED_FACE = os.path.join(OUTPUT_DIR, "CMF_Nothing_Modular.face")
DIST_DIR = "dist"
REPORT_PATH = os.path.join(DIST_DIR, "BUILD_REPORT.md")


def hexdump(buf: bytes, start: int = 0, end: int | None = None) -> str:
    if end is None:
        end = len(buf)
    lines = []
    for off in range(start, min(end, len(buf)), 16):
        chunk = buf[off : min(off + 16, end)]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"  {off:04x}: {hex_part:<47}  |{ascii_part}|")
    return "\n".join(lines)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_compiled_file() -> str | None:
    if os.path.isfile(PREFERRED_FACE):
        return PREFERRED_FACE
    if os.path.isdir(OUTPUT_DIR):
        candidates = sorted(
            os.path.join(OUTPUT_DIR, f)
            for f in os.listdir(OUTPUT_DIR)
            if f.lower().endswith((".face", ".bin")) and os.path.isfile(os.path.join(OUTPUT_DIR, f))
        )
        if candidates:
            return candidates[0]
    return None


def main() -> int:
    compiled_path = find_compiled_file()
    if not compiled_path:
        print(f"ERROR: No compiled .face/.bin file found in {OUTPUT_DIR}", file=sys.stderr)
        if os.path.isdir(OUTPUT_DIR):
            print(f"Contents of {OUTPUT_DIR}: {os.listdir(OUTPUT_DIR)}", file=sys.stderr)
        return 1

    data = bytearray(open(compiled_path, "rb").read())
    print(f"Compiled file: {compiled_path} ({len(data)} bytes)")
    print("Header [0:96]:")
    print(hexdump(data, 0, 96))

    magic4 = bytes(data[0:4])
    magic8 = bytes(data[0:8])
    report_lines = [
        "## Build Summary",
        "",
        f"- **Source file:** `{compiled_path}`",
        f"- **Binary size:** `{len(data)}` bytes (`{len(data) / 1024:.1f} KB`)",
    ]

    if magic8 == b"FaceFile":
        fmt = "FaceFile V1 (Xiaomi Watch Color / Color Sport)"
        raw_title = bytes(data[0x1A:0x46])
        title = raw_title.decode("utf-16le", errors="replace").split("\x00", 1)[0]
        preview_idx = struct.unpack_from("<I", data, 0x46)[0] if len(data) >= 0x4A else None
        block_count = struct.unpack_from("<I", data, 0x14A)[0] if len(data) >= 0x14E else None
        print(f"\nDetected {fmt}")
        print(f"  Title (0x1A..0x45 UTF-16LE): {title!r}")
        print(f"  Preview index (0x46)       : {preview_idx}")
        print(f"  Block count (0x14A)        : {block_count}")
        print("  Action                     : Leaving binary untouched (no ASCII ID patch at [40:49])")
        report_lines += [
            f"- **Format:** `{fmt}`",
            f"- **Title (`0x1A..0x45`, UTF-16LE):** `{title}`",
            f"- **Preview index (`0x46`):** `{preview_idx}`",
            f"- **Block count (`0x14A`):** `{block_count}`",
            "- **ID Patch:** Not applied (FaceFile V1 stores the UTF-16LE title at `0x1A..0x45`, not an ASCII ID at `[40:49]`)",
        ]
    elif magic4 in (b"\x5a\xa5\x34\x12", b"\x12\x34\xa5\x5a") or magic8 in (
        b"\x00\x00\x06\x07\x00\x02\x00\x01",
        b"\x07\x06\x00\x00\x01\x00\x02\x00",
    ):
        fmt = "FaceFile V2" if magic4 in (b"\x5a\xa5\x34\x12", b"\x12\x34\xa5\x5a") else "FaceFile V3"
        id_slice = bytes(data[40:49])
        if len(id_slice) != 9 or not all(48 <= b <= 57 for b in id_slice):
            print(f"ERROR: {fmt} expected 9 ASCII digits at [40:49], got {id_slice!r}", file=sys.stderr)
            print(hexdump(data, 0, 256))
            return 1
        old_id = id_slice.decode("ascii")
        print(f"\nDetected {fmt}; patching ID [40:49] {old_id} -> {TARGET_ID.decode('ascii')}")
        data[40:49] = TARGET_ID
        print("Header [0:80] AFTER patch:")
        print(hexdump(data, 0, 80))
        report_lines += [
            f"- **Format:** `{fmt}`",
            f"- **ID Patch (`[40:49]`):** `{old_id}` -> `{TARGET_ID.decode('ascii')}`",
        ]
    else:
        print(f"\nERROR: Unknown watch face binary magic: {magic8.hex()} ({magic8!r})", file=sys.stderr)
        print("Header [0:256]:")
        print(hexdump(data, 0, 256))
        matches = [(m.start(), m.group(0)) for m in re.finditer(rb"[0-9]{5,}", bytes(data[:256]))]
        print(f"ASCII digit sequences in [0:256]: {matches}")
        return 1

    os.makedirs(DIST_DIR, exist_ok=True)
    face_out = os.path.join(DIST_DIR, "CMF_Nothing_Modular.face")
    bin_out = os.path.join(DIST_DIR, "CMF_Nothing_Modular.bin")
    with open(face_out, "wb") as f:
        f.write(data)
    with open(bin_out, "wb") as f:
        f.write(data)

    preview_png = os.path.join("CMF_Nothing_Modular", "images", "preview.png")
    mwz_out = os.path.join(DIST_DIR, "CMF_Nothing_Modular.mwz")
    build_mwz(bin_out, preview_png, mwz_out, name="CMF Modular")
    mwz_info = verify_mwz(mwz_out, expected_bin_path=bin_out)
    report_lines.append(
        f"- **MWZ Package:** `CMF_Nothing_Modular.mwz` (`{mwz_info['size']}` bytes, `MWZ VERIFICATION PASSED` — `preview/preview.png`, `resources/manifest.xml`, `uidmap.map`, `face.bin`)"
    )

    for extra in ("CMF_Nothing_Modular_ColorSport.zip", "normal_render.png", "aod_render.png"):
        if os.path.isfile(extra):
            shutil.copy2(extra, os.path.join(DIST_DIR, extra))

    report_lines += [
        "",
        "### Header Hex Dump `[0:80]`",
        "```text",
        hexdump(data, 0, 80),
        "```",
        "",
        "### Release Artifacts (SHA-256)",
        "| File | Bytes | SHA-256 |",
        "| --- | ---: | --- |",
    ]

    print("\ndist/ contents & SHA-256:")
    for fname in sorted(os.listdir(DIST_DIR)):
        if fname == "BUILD_REPORT.md":
            continue
        fpath = os.path.join(DIST_DIR, fname)
        if os.path.isfile(fpath):
            sz = os.path.getsize(fpath)
            sha = sha256_file(fpath)
            print(f"  {fname:<36} {sz:>8} bytes  sha256={sha}")
            report_lines.append(f"| `{fname}` | `{sz}` | `{sha}` |")

    with open(REPORT_PATH, "w", encoding="utf-8") as rf:
        rf.write("\n".join(report_lines) + "\n")

    print(f"\nWrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
