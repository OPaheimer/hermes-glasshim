#!/usr/bin/env python3
"""Inject GlassShim.dylib into the Hermes Agent bundle.

Adds an LC_LOAD_WEAK_DYLIB load command (in place, into the header padding) to the
three Mach-Os that bind the iOS 26 glass symbols, and copies the dylib into
Frameworks/.  Weak, not strong: if the dylib is ever missing the app degrades
instead of refusing to launch.

Usage: inject_shim.py <extracted-payload-root> <path-to-GlassShim.dylib>
       e.g. inject_shim.py /tmp/work/Payload /path/GlassShim.dylib
"""
from __future__ import annotations

import shutil
import struct
import sys
from pathlib import Path

MH_MAGIC_64 = 0xFEEDFACF
LC_SEGMENT_64 = 0x19
LC_LOAD_WEAK_DYLIB = 0x80000018
HEADER_SIZE = 32
CMD_SIZE_BASE = 24  # cmd + cmdsize + name offset


def align8(n: int) -> int:
    return (n + 7) & ~7


def first_section_offset(data: bytes | bytearray, ncmds: int) -> int:
    """Lowest file offset of any section — the start of real data after the header."""
    off = HEADER_SIZE
    lowest = len(data)
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmdsize < 8:
            break
        if cmd == LC_SEGMENT_64:
            nsects = struct.unpack_from("<I", data, off + 64)[0]
            sec = off + 72
            for _s in range(nsects):
                sect_off = struct.unpack_from("<I", data, sec + 48)[0]
                if 0 < sect_off < lowest:
                    lowest = sect_off
                sec += 80
        off += cmdsize
    return lowest


def inject(macho: Path, install_name: str, dry: bool = False) -> dict:
    data = bytearray(macho.read_bytes())
    magic = struct.unpack_from("<I", data, 0)[0]
    if magic != MH_MAGIC_64:
        raise SystemExit(f"{macho}: not a 64-bit little-endian Mach-O (magic {magic:#x})")

    ncmds, sizeofcmds = struct.unpack_from("<II", data, 16)
    name = install_name.encode() + b"\x00"
    need = align8(CMD_SIZE_BASE + len(name))

    # already injected?
    off = HEADER_SIZE
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmd == LC_LOAD_WEAK_DYLIB and data[off + 24 : off + 24 + len(name)] == name:
            return {"macho": macho.name, "status": "already present"}
        if cmdsize < 8:
            break
        off += cmdsize

    lst = first_section_offset(data, ncmds)
    slack = lst - (HEADER_SIZE + sizeofcmds)
    if slack < need:
        return {"macho": macho.name, "status": "NO SPACE", "slack": slack, "need": need}

    at = HEADER_SIZE + sizeofcmds
    # dylib_command: cmd, cmdsize, name.offset, timestamp, current_version, compat
    struct.pack_into("<IIIIII", data, at, LC_LOAD_WEAK_DYLIB, need,
                     CMD_SIZE_BASE, 2, 0x00010000, 0x00010000)
    data[at + CMD_SIZE_BASE : at + CMD_SIZE_BASE + len(name)] = name
    for i in range(at + CMD_SIZE_BASE + len(name), at + need):
        data[i] = 0
    struct.pack_into("<II", data, 16, ncmds + 1, sizeofcmds + need)

    if not dry:
        macho.write_bytes(bytes(data))
    return {"macho": macho.name, "status": "injected", "slack_used": need, "slack_left": slack - need}


# iOS 18 does not ship this Swift runtime library; HermesMobile binds two
# Darwin.errno accessors from it.  GlassShim exports them, so the load command is
# retargeted at it (shorter path -> in-place edit, cmdsize untouched).
SWIFT_RUNTIME_RETARGET = (
    b"/usr/lib/swift/libswift_DarwinFoundation1.dylib",
    b"@executable_path/Frameworks/GlassShim.dylib",
)

LC_LOAD_DYLIB = 0x0C


def retarget_dylib(macho: Path, old: bytes, new: bytes) -> dict:
    """Point the LC_LOAD_DYLIB that loads `old` at `new` (new must not be longer).

    Idempotent: a binary that already names `new` and no longer `old` reports
    "already retargeted".  Scans every load command first — the bundle may already
    import `new` for another reason (Duet links libswiftDarwin directly too), so
    stopping at the first match would silently skip the actual rewrite.
    """
    data = bytearray(macho.read_bytes())
    if len(new) > len(old):
        return {"macho": macho.name, "retarget": "NEW PATH TOO LONG"}
    ncmds, _ = struct.unpack_from("<II", data, 16)
    off = HEADER_SIZE
    patched = freed = 0
    seen_new = False
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmdsize < 8:
            break
        if cmd == LC_LOAD_DYLIB:
            name_off = struct.unpack_from("<I", data, off + 8)[0]
            start = off + name_off
            end = data.index(b"\x00", start)
            cur = bytes(data[start:end])
            if cur == new:
                seen_new = True
            elif cur == old:
                pad = end - start
                data[start:start + len(new)] = new
                for i in range(start + len(new), end):
                    data[i] = 0
                patched += 1
                freed = pad - len(new)
        off += cmdsize
    if patched:
        macho.write_bytes(bytes(data))
        return {"macho": macho.name, "retarget": "retargeted", "freed": freed, "count": patched}
    return {"macho": macho.name, "retarget": "already retargeted" if seen_new else "not found"}


TARGETS = [
    ("HermesMobile.app/HermesMobile", "@executable_path/Frameworks/GlassShim.dylib"),
    ("HermesMobile.app/PlugIns/HermesMobileControls.appex/HermesMobileControls",
     "@executable_path/../../Frameworks/GlassShim.dylib"),
    ("HermesMobile.app/PlugIns/HermesMobileShare.appex/HermesMobileShare",
     "@executable_path/../../Frameworks/GlassShim.dylib"),
]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    payload = Path(sys.argv[1])
    shim = Path(sys.argv[2]).resolve()
    if not shim.is_file():
        raise SystemExit(f"no such dylib: {shim}")

    app = payload / "HermesMobile.app"
    dest = app / "Frameworks" / shim.name
    shutil.copyfile(shim, dest)
    dest.chmod(0o755)
    print(f"copied {shim.name} -> {dest}  ({dest.stat().st_size} bytes)")

    rc = 0
    for rel, install_name in TARGETS:
        macho = payload / rel
        if not macho.is_file():
            print(f"MISSING {macho}")
            rc = 1
            continue
        res = inject(macho, install_name)
        print(f"  {res}")
        if res["status"] not in ("injected", "already present"):
            rc = 1
        if rel.endswith("/HermesMobile"):
            r2 = retarget_dylib(macho, *SWIFT_RUNTIME_RETARGET)
            print(f"  {r2}")
            if r2["retarget"] not in ("retargeted", "already retargeted"):
                rc = 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
