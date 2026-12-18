#!/usr/bin/env python3
"""Rewrite the shim's own module name inside the built dylib.

The dylib is compiled as module `ShimUIX` (7 chars) because a module literally named
`SwiftUI` cannot import Apple's SwiftUI.  Swift bakes the module name into mangled
symbols, so swapping the literal bytes `7ShimUIX` -> `7SwiftUI` (same length: 8 bytes
each) makes every symbol line up with what the app binds.
"""
from __future__ import annotations

import sys
from pathlib import Path

SRC = b"7ShimUIX"
DST = b"7SwiftUI"

assert len(SRC) == len(DST), "in-place patch requires equal lengths"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    data = path.read_bytes()
    n = data.count(SRC)
    if n == 0:
        print(f"no occurrences of {SRC!r} in {path}")
        return 1
    out = data.replace(SRC, DST)
    path.write_bytes(out)
    print(f"rewrote {n} occurrence(s) of {SRC!r} -> {DST!r} in {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
