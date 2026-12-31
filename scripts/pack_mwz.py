#!/usr/bin/env python3
"""Package and verify a compiled Xiaomi watch face binary as a .mwz (Mi Watch Zip) archive."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
import zipfile

FIXED_TIME = (2026, 12, 31, 0, 0, 0)
DIR_ATTR = 0o40755
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
VALID_BIN_MAGICS = (b"FaceFile", b"\x5a\xa5")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _found_manifest(directory: str) -> str | None:
    """Depth-first search for manifest.xml (mirrors DialFileUtils.foundManifest)."""
    for entry in sorted(os.listdir(directory)):
        full = os.path.join(directory, entry)
        if os.path.isdir(full):
            found = _found_manifest(full)
            if found:
                return found
        elif entry == "manifest.xml":
            return full
    return None


def _safe_extract(zf: zipfile.ZipFile, root: str) -> None:
    root_real = os.path.realpath(root)
    for info in zf.infolist():
        target = os.path.realpath(os.path.join(root_real, info.filename))
        if target != root_real and not target.startswith(root_real + os.sep):
            raise ValueError(f"Unsafe path in archive: {info.filename}")
    zf.extractall(root_real)


def build_mwz(
    bin_path: str,
    preview_png_path: str,
    out_mwz_path: str,
    name: str = "CMF Modular",
) -> None:
    """Build a deterministic .mwz archive matching Mi Fitness DialFileUtils.checkUnzipFiles."""
    if not os.path.isfile(bin_path) or os.path.getsize(bin_path) == 0:
        raise FileNotFoundError(f"Watch face binary missing or empty: {bin_path}")
    if not os.path.isfile(preview_png_path) or os.path.getsize(preview_png_path) == 0:
        raise FileNotFoundError(f"Preview PNG missing or empty: {preview_png_path}")

    with open(bin_path, "rb") as f:
        bin_bytes = f.read()
    with open(preview_png_path, "rb") as f:
        preview_bytes = f.read()

    if not preview_bytes.startswith(PNG_MAGIC):
        raise ValueError(f"Preview file is not a valid PNG: {preview_png_path}")

    manifest_xml = (
        f'<?xml version="1.0" encoding="utf-8"?>\n'
        f'<watchface name="{xml_escape(name)}"/>\n'
    ).encode("utf-8")

    out_dir = os.path.dirname(os.path.abspath(out_mwz_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with zipfile.ZipFile(out_mwz_path, "w") as zf:
        for dir_name in ("preview/", "resources/"):
            info = zipfile.ZipInfo(dir_name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = DIR_ATTR << 16
            if dir_name == "preview/":
                zf.writestr(info, b"")
                file_info = zipfile.ZipInfo("preview/preview.png", FIXED_TIME)
                file_info.compress_type = zipfile.ZIP_DEFLATED
                file_info.external_attr = 0o100644 << 16
                zf.writestr(file_info, preview_bytes)
            else:
                zf.writestr(info, b"")
                file_info = zipfile.ZipInfo("resources/manifest.xml", FIXED_TIME)
                file_info.compress_type = zipfile.ZIP_DEFLATED
                file_info.external_attr = 0o100644 << 16
                zf.writestr(file_info, manifest_xml)

        uidmap_info = zipfile.ZipInfo("uidmap.map", FIXED_TIME)
        uidmap_info.compress_type = zipfile.ZIP_DEFLATED
        uidmap_info.external_attr = 0o100644 << 16
        zf.writestr(uidmap_info, b"")

        bin_info = zipfile.ZipInfo("face.bin", FIXED_TIME)
        bin_info.compress_type = zipfile.ZIP_DEFLATED
        bin_info.external_attr = 0o100644 << 16
        zf.writestr(bin_info, bin_bytes)


def verify_mwz(mwz_path: str, expected_bin_path: str | None = None) -> dict:
    """Verify an .mwz archive offline against Mi Fitness checkUnzipFiles rules."""
    if not os.path.isfile(mwz_path):
        raise FileNotFoundError(f"MWZ file not found: {mwz_path}")

    with zipfile.ZipFile(mwz_path, "r") as zf:
        bad_member = zf.testzip()
        if bad_member is not None:
            raise ValueError(f"Corrupt ZIP entry: {bad_member}")
        entries = [info.filename for info in zf.infolist()]

        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.realpath(os.path.join(tmp, "unzip"))
            os.makedirs(root)
            _safe_extract(zf, root)

            manifest_path = _found_manifest(root)
            if not manifest_path:
                raise ValueError("FAIL: manifest.xml not found in archive")

            # Ensure manifest.xml parses as well-formed XML.
            ET.parse(manifest_path)

            grandparent = os.path.realpath(os.path.dirname(os.path.dirname(manifest_path)))
            if grandparent != root and not grandparent.startswith(root + os.sep):
                raise ValueError("FAIL: manifest.xml is placed too close to ZIP root")

            names = os.listdir(grandparent)
            preview_dir = os.path.join(grandparent, "preview")
            resources_dir = os.path.join(grandparent, "resources")
            uidmap_path = os.path.join(grandparent, "uidmap.map")
            bins = sorted(n for n in names if n.endswith(".bin") and os.path.isfile(os.path.join(grandparent, n)))

            if not os.path.isdir(preview_dir):
                raise ValueError("FAIL: preview/ directory missing in package root")
            preview_png = os.path.join(preview_dir, "preview.png")
            if not os.path.isfile(preview_png) or os.path.getsize(preview_png) == 0:
                raise ValueError("FAIL: preview/preview.png missing or empty")
            with open(preview_png, "rb") as pf:
                if not pf.read(len(PNG_MAGIC)).startswith(PNG_MAGIC):
                    raise ValueError("FAIL: preview/preview.png does not have valid PNG signature")

            if not os.path.isdir(resources_dir) or not os.path.isfile(os.path.join(resources_dir, "manifest.xml")):
                raise ValueError("FAIL: resources/manifest.xml missing in package root")

            if not os.path.isfile(uidmap_path):
                raise ValueError("FAIL: uidmap.map missing in package root")

            if not bins:
                raise ValueError("FAIL: no *.bin file found in package root")

            bin_name = bins[0]
            bin_full = os.path.join(grandparent, bin_name)
            with open(bin_full, "rb") as bf:
                bin_bytes = bf.read()
            if not bin_bytes:
                raise ValueError(f"FAIL: {bin_name} is empty")
            if not any(bin_bytes.startswith(m) for m in VALID_BIN_MAGICS):
                raise ValueError(
                    f"FAIL: {bin_name} has unexpected magic {bin_bytes[:8].hex()!r} (expected FaceFile or 5AA5)"
                )

            if expected_bin_path is not None:
                with open(expected_bin_path, "rb") as ef:
                    expected_bytes = ef.read()
                if bin_bytes != expected_bytes:
                    raise ValueError(f"FAIL: {bin_name} inside MWZ does not match {expected_bin_path} byte-for-byte")

    size = os.path.getsize(mwz_path)
    sha256 = _sha256_file(mwz_path)
    print(f"MWZ archive: {mwz_path} ({size} bytes, sha256={sha256})")
    print(f"  Entries ({len(entries)}): {', '.join(entries)}")
    print(f"  Payload: {bin_name} ({len(bin_bytes)} bytes, magic={bin_bytes[:8]!r})")
    print("MWZ VERIFICATION PASSED")
    return {
        "size": size,
        "sha256": sha256,
        "entries": entries,
        "bin_name": bin_name,
        "bin_size": len(bin_bytes),
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print("Usage: python3 scripts/pack_mwz.py <bin_path> <preview_png_path> <out_mwz_path>", file=sys.stderr)
        return 2
    bin_path, preview_png_path, out_mwz_path = args
    build_mwz(bin_path, preview_png_path, out_mwz_path, name="CMF Modular")
    verify_mwz(out_mwz_path, expected_bin_path=bin_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
