#!/usr/bin/env python3
"""Inspect compiled .face header, patch 9-digit Watchface ID at [40:49], and stage dist/ artifacts."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys

TARGET_ID = b"167892041"
COMPILED_FACE = os.path.join("CMF_Nothing_Modular", "output", "CMF_Nothing_Modular.face")
DIST_DIR = "dist"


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


def main() -> int:
    if not os.path.isfile(COMPILED_FACE):
        print(f"ERROR: Compiled file not found: {COMPILED_FACE}", file=sys.stderr)
        return 1

    data = bytearray(open(COMPILED_FACE, "rb").read())
    print(f"Compiled size: {len(data)} bytes")
    print("Header [0:96] BEFORE patch:")
    print(hexdump(data, 0, 96))

    id_slice = bytes(data[40:49])
    if len(id_slice) != 9 or not all(48 <= b <= 57 for b in id_slice):
        print(
            f"\nERROR: Expected 9 ASCII digits at [40:49], got {id_slice!r}",
            file=sys.stderr,
        )
        print("Header [0:256] scan:")
        print(hexdump(data, 0, 256))
        matches = [(m.start(), m.group(0)) for m in re.finditer(rb"[0-9]{5,}", bytes(data[:256]))]
        print(f"ASCII digit sequences in [0:256]: {matches}")
        return 1

    print(f"\nFound existing ID at [40:49]: {id_slice.decode('ascii')} -> patching to {TARGET_ID.decode('ascii')}")
    data[40:49] = TARGET_ID
    print("Header [0:80] AFTER patch:")
    print(hexdump(data, 0, 80))

    os.makedirs(DIST_DIR, exist_ok=True)
    face_out = os.path.join(DIST_DIR, "CMF_Nothing_Modular.face")
    bin_out = os.path.join(DIST_DIR, "CMF_Nothing_Modular.bin")
    with open(face_out, "wb") as f:
        f.write(data)
    with open(bin_out, "wb") as f:
        f.write(data)

    for extra in ("CMF_Nothing_Modular_ColorSport.zip", "normal_render.png", "aod_render.png"):
        if os.path.isfile(extra):
            shutil.copy2(extra, os.path.join(DIST_DIR, extra))

    print("\ndist/ contents & SHA-256:")
    for fname in sorted(os.listdir(DIST_DIR)):
        fpath = os.path.join(DIST_DIR, fname)
        if os.path.isfile(fpath):
            print(f"  {fname:<36} {os.path.getsize(fpath):>8} bytes  sha256={sha256_file(fpath)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
