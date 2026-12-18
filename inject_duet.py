#!/usr/bin/env python3
"""Wire GlassShim into the Claude Duet (Aibo) bundle.

Does three things to Payload/Aibo.app/Aibo:
  1. copies GlassShim.dylib into Frameworks/
  2. adds an LC_LOAD_WEAK_DYLIB for it
  3. retargets the three libswift_DarwinFoundation{1,2,3}.dylib load commands at
     /usr/lib/swift/libswiftDarwin.dylib — those libs do not exist on iOS 18, but the
     Darwin overlay symbols the app binds from them (errno, POSIXErrorCode, log10,
     stderr, SIG_IGN) all live in libswiftDarwin, which iOS 18 does ship.

Usage: inject_duet.py <Payload-dir> <path-to-GlassShim.dylib>
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_shim import inject, retarget_dylib

APP = "Aibo.app"
EXEC = "Aibo"
INSTALL_NAME = "@executable_path/Frameworks/GlassShim.dylib"
DARWIN_TARGET = b"/usr/lib/swift/libswiftDarwin.dylib"
DARWIN_SOURCES = [
    b"/usr/lib/swift/libswift_DarwinFoundation1.dylib",
    b"/usr/lib/swift/libswift_DarwinFoundation2.dylib",
    b"/usr/lib/swift/libswift_DarwinFoundation3.dylib",
]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    payload, shim = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    app = payload / APP
    dest = app / "Frameworks" / shim.name
    shutil.copyfile(shim, dest)
    dest.chmod(0o755)
    print(f"copied {shim.name} -> {dest} ({dest.stat().st_size} bytes)")

    macho = app / EXEC
    rc = 0
    res = inject(macho, INSTALL_NAME)
    print(" ", res)
    rc |= res["status"] not in ("injected", "already present")
    for old in DARWIN_SOURCES:
        res = retarget_dylib(macho, old, DARWIN_TARGET)
        print(" ", res)
        rc |= res["retarget"] not in ("retargeted", "already retargeted")
    return 1 if rc else 0


if __name__ == "__main__":
    raise SystemExit(main())
