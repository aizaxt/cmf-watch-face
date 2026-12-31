#!/usr/bin/env python3
"""Inject base64-encoded watch face payloads & metadata into cmf_watch_download.html and verify SHA-256."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import sys

BASE_DIR = "/home/antigravity/cmf-watch-face"
HTML_PATH = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/d536d284-22a7-48df-8cd6-9773ad151e45/cmf_watch_download.html"

ZIP_PATH = os.path.join(BASE_DIR, "CMF_Nothing_Modular_ColorSport.zip")
NORMAL_PNG_PATH = os.path.join(BASE_DIR, "normal_render.png")
AOD_PNG_PATH = os.path.join(BASE_DIR, "aod_render.png")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    for p in (ZIP_PATH, NORMAL_PNG_PATH, AOD_PNG_PATH, HTML_PATH):
        if not os.path.isfile(p):
            print(f"ERROR: Missing required file: {p}", file=sys.stderr)
            return 1

    zip_bytes = open(ZIP_PATH, "rb").read()
    normal_bytes = open(NORMAL_PNG_PATH, "rb").read()
    aod_bytes = open(AOD_PNG_PATH, "rb").read()

    zip_b64 = base64.b64encode(zip_bytes).decode("ascii")
    normal_b64 = base64.b64encode(normal_bytes).decode("ascii")
    aod_b64 = base64.b64encode(aod_bytes).decode("ascii")

    zip_size_str = f"{len(zip_bytes) / 1024:.1f} KB"
    zip_sha = sha256_hex(zip_bytes)
    normal_sha = sha256_hex(normal_bytes)
    aod_sha = sha256_hex(aod_bytes)

    html = open(HTML_PATH, "r", encoding="utf-8").read()
    replacements = {
        "__ZIP_B64__": zip_b64,
        "__NORMAL_PNG_B64__": normal_b64,
        "__AOD_PNG_B64__": aod_b64,
        "__ZIP_SIZE__": zip_size_str,
        "__ZIP_SHA256__": zip_sha,
    }
    for token, val in replacements.items():
        if token not in html:
            print(f"ERROR: Placeholder {token} not found in HTML", file=sys.stderr)
            return 1
        html = html.replace(token, val)

    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    # Re-read and round-trip verify every embedded payload and placeholder
    verified_html = open(HTML_PATH, "r", encoding="utf-8").read()
    for token in replacements:
        if token in verified_html:
            print(f"ERROR: Leftover placeholder detected: {token}", file=sys.stderr)
            return 1

    checks = [
        ("ZIP_B64", zip_sha, len(zip_bytes)),
        ("NORMAL_PNG_B64", normal_sha, len(normal_bytes)),
        ("AOD_PNG_B64", aod_sha, len(aod_bytes)),
    ]
    for const_name, expected_sha, expected_len in checks:
        m = re.search(rf'const {const_name} = "([A-Za-z0-9+/=]+)";', verified_html)
        if not m:
            print(f"ERROR: Could not extract const {const_name} from HTML", file=sys.stderr)
            return 1
        decoded = base64.b64decode(m.group(1), validate=True)
        actual_sha = sha256_hex(decoded)
        if actual_sha != expected_sha or len(decoded) != expected_len:
            print(
                f"ERROR: Integrity mismatch for {const_name}: len {len(decoded)} vs {expected_len}, sha {actual_sha} vs {expected_sha}",
                file=sys.stderr,
            )
            return 1
        print(f"OK  {const_name:<15} {len(decoded):>7} bytes  sha256={actual_sha}")

    print(f"HTML size: {len(verified_html.encode('utf-8')) / 1024:.1f} KB")
    print("HASH VERIFICATION PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
