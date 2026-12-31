#!/usr/bin/env python3
"""Verify round-trip unpacked .fprj project files and extracted PNG assets in unpack_test/."""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET

UNPACK_DIR = "unpack_test"


def main() -> int:
    if not os.path.isdir(UNPACK_DIR):
        print(f"ERROR: Directory not found: {UNPACK_DIR}", file=sys.stderr)
        return 1

    fprj_files: list[str] = []
    png_count = 0
    for root, dirs, files in os.walk(UNPACK_DIR):
        dirs.sort()
        files.sort()
        for f in files:
            p = os.path.join(root, f)
            if f.lower().endswith(".fprj"):
                fprj_files.append(p)
            elif f.lower().endswith(".png"):
                png_count += 1
                if os.path.getsize(p) == 0:
                    print(f"ERROR: Empty extracted PNG: {p}", file=sys.stderr)
                    return 1

    print(f"Found {len(fprj_files)} .fprj file(s) and {png_count} non-empty PNG file(s) under {UNPACK_DIR}/")
    for root, dirs, files in os.walk(UNPACK_DIR):
        rel = os.path.relpath(root, UNPACK_DIR)
        print(f"  DIR {rel}: {len(files)} files")

    if not fprj_files:
        print("ERROR: unpack.exe did not produce any .fprj file", file=sys.stderr)
        return 1

    normal_widgets = 0
    aod_found = False

    for fp in sorted(fprj_files):
        rel = os.path.relpath(fp, UNPACK_DIR)
        is_aod = "aod" in rel.lower().split(os.sep)[:-1] or os.path.basename(fp).lower() == "aod.fprj"
        tree = ET.parse(fp)
        root_el = tree.getroot()
        screen = root_el.find("Screen")
        widgets = screen.findall("Widget") if screen is not None else []
        print(f"\n=== {rel} ({'AOD' if is_aod else 'NORMAL'}) ===")
        print(f"  FaceProject attrs: {root_el.attrib}")
        print(f"  Screen attrs     : {screen.attrib if screen is not None else None}")
        print(f"  Widget count     : {len(widgets)}")
        for w in widgets:
            print(f"    - Name={w.attrib.get('Name')!r} Shape={w.attrib.get('Shape')!r} X={w.attrib.get('X')} Y={w.attrib.get('Y')} W={w.attrib.get('Width')} H={w.attrib.get('Height')}")
        if is_aod:
            aod_found = True
        else:
            normal_widgets = max(normal_widgets, len(widgets))

    print(f"\nSummary: normal_widgets={normal_widgets}, aod_found={aod_found}, total_pngs={png_count}")
    if normal_widgets < 15:
        print(f"ERROR: Expected at least 15 Normal widgets, got {normal_widgets}", file=sys.stderr)
        return 1

    print("ROUND-TRIP CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
