#!/usr/bin/env python3
"""Build the iOS-18 "what exists" surface from the SDK's .tbd text stubs.

Emits one line per symbol:  <image> <symbol-with-mach-o-underscore>

Handles tbd v4 inline arrays (`symbols: [ _a, _b ]`), block lists, and the
objc-classes / objc-eh-types sections that the earlier one-line parser missed.

Usage: tbd_surface.py images.txt <sdk-path> out.txt
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECTIONS = {
    "symbols",
    "weak-symbols",
    "thread-local-symbols",
    "reexported_symbols",
    "objc-classes",
    "objc-eh-types",
}
OBJC_PREFIX = {"objc-classes": "_OBJC_CLASS_$_", "objc-eh-types": "_OBJC_EHTYPE_$_"}
SECTION_RE = re.compile(r"^\s*([a-z_-]+):\s*(.*?)\s*$")


def find_tbd(sdk: Path, img: str) -> Path | None:
    stem = img[:-6] if img.endswith(".dylib") else img
    cands = [
        sdk / "System/Library/Frameworks" / f"{img}.framework" / f"{img}.tbd",
        sdk / "System/Library/PrivateFrameworks" / f"{img}.framework" / f"{img}.tbd",
        sdk / "usr/lib" / f"{stem}.tbd",
        sdk / "usr/lib/swift" / f"{stem}.tbd",
        sdk / "usr/lib/system" / f"{stem}.tbd",
        sdk / "usr/lib/system" / img / f"{img}.tbd",
    ]
    for c in cands:
        if c.is_file():
            return c
    return None


def parse_tbd(path: Path) -> list[tuple[str, str]]:
    lines = path.read_text(errors="ignore").splitlines()
    out: list[tuple[str, str]] = []
    for i, line in enumerate(lines):
        m = SECTION_RE.match(line)
        if not m or m.group(1) not in SECTIONS:
            continue
        key, rest = m.group(1), m.group(2)
        items: list[str] = []
        if rest.startswith("["):
            items = [x.strip() for x in rest.strip("[]").split(",") if x.strip()]
        else:
            for j in range(i + 1, len(lines)):
                s = lines[j].strip()
                if not s.startswith("-"):
                    break
                items.append(s[1:].strip().rstrip(","))
        prefix = OBJC_PREFIX.get(key, "")
        for it in items:
            it = it.strip().strip(",").strip('"').strip()
            if it:
                out.append((prefix, it))
    return out


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    images, sdk, out_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    seen: set[str] = set()
    notfound: list[str] = []
    for img in [l.strip() for l in images.read_text().splitlines() if l.strip()]:
        tbd = find_tbd(sdk, img)
        if tbd is None:
            notfound.append(img)
            continue
        for prefix, sym in parse_tbd(tbd):
            seen.add(f"{img} {prefix}{sym}")
    out_path.write_text("\n".join(sorted(seen)) + "\n")
    print(f"images: {len(images.read_text().splitlines())}, no tbd: {len(notfound)}, symbols: {len(seen)}")
    if notfound:
        Path("notfound.txt").write_text("\n".join(notfound) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
