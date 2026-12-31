#!/usr/bin/env python3
"""Verify round-trip unpacked .fprj project files and PNG assets, appending summary to dist/BUILD_REPORT.md."""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET

UNPACK_DIR = "unpack_test"
REPORT_PATH = os.path.join("dist", "BUILD_REPORT.md")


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
    md_lines = ["", "## Round-Trip Unpack Verification", ""]

    import re

    for fp in sorted(fprj_files):
        rel = os.path.relpath(fp, UNPACK_DIR)
        is_aod = "aod" in rel.lower().split(os.sep)[:-1] or os.path.basename(fp).lower() == "aod.fprj"
        raw_bytes = open(fp, "rb").read()
        raw_text = raw_bytes.decode("utf-8-sig", errors="replace")
        raw_text = re.sub(r'<\?xml[^>]*\?>', "", raw_text, count=1)
        root_el = ET.fromstring(raw_text.strip())
        screen = root_el.find("Screen")
        widgets = screen.findall("Widget") if screen is not None else []
        kind = "AOD" if is_aod else "NORMAL"
        print(f"\n=== {rel} ({kind}) ===")
        print(f"  FaceProject attrs: {root_el.attrib}")
        print(f"  Screen attrs     : {screen.attrib if screen is not None else None}")
        print(f"  Widget count     : {len(widgets)}")
        md_lines += [
            f"### `{rel}` ({kind})",
            f"- **FaceProject:** `{root_el.attrib}`",
            f"- **Screen:** `{screen.attrib if screen is not None else None}`",
            f"- **Widgets (`{len(widgets)}`):**",
        ]
        for w in widgets:
            desc = (
                f"`{w.attrib.get('Name')}` (Shape `{w.attrib.get('Shape')}`, "
                f"pos `{w.attrib.get('X')},{w.attrib.get('Y')}`, "
                f"size `{w.attrib.get('Width')}x{w.attrib.get('Height')}`)"
            )
            print(f"    - {desc}")
            md_lines.append(f"  - {desc}")
        if is_aod:
            aod_found = True
        else:
            normal_widgets = max(normal_widgets, len(widgets))

    md_lines += [
        "",
        f"- **Extracted PNG count:** `{png_count}`",
        f"- **AOD packed:** `{'Yes' if aod_found else 'No'}`",
        f"- **Status:** `{'ROUND-TRIP CHECK PASSED' if normal_widgets >= 15 else 'FAILED'}`",
    ]

    if os.path.isdir("dist"):
        with open(REPORT_PATH, "a", encoding="utf-8") as rf:
            rf.write("\n".join(md_lines) + "\n")

    print(f"\nSummary: normal_widgets={normal_widgets}, aod_found={aod_found}, total_pngs={png_count}")
    if normal_widgets < 15:
        print(f"ERROR: Expected at least 15 Normal widgets, got {normal_widgets}", file=sys.stderr)
        return 1

    print("ROUND-TRIP CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
