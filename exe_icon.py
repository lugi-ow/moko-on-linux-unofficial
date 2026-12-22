#!/usr/bin/env python3
"""exe_icon.py SOURCE ICON_ROOT NAME: put the icon of a Windows .exe or .ico into a hicolor folder.
Example: exe_icon.py Moko.exe ~/.local/share/icons/hicolor apps/moko (sizes 256 to 48)."""
import io
import os
import struct
import sys

from PIL import Image


def ico_from_exe(data):
    """Build an .ico in memory from the first icon group in a PE file's resources."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    n_sections, opt_size = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    opt = pe + 24
    dirs = opt + (112 if struct.unpack_from("<H", data, opt)[0] == 0x20B else 96)
    res_rva = struct.unpack_from("<I", data, dirs + 2 * 8)[0]
    sections = [struct.unpack_from("<IIII", data, opt + opt_size + 40 * i + 8) for i in range(n_sections)]

    def off(rva):
        for vsize, va, rsize, raw in sections:
            if va <= rva < va + max(vsize, rsize):
                return rva - va + raw
        raise ValueError("address outside the file")

    base = off(res_rva)

    def entries(at):
        named, ids = struct.unpack_from("<HH", data, at + 12)
        return [struct.unpack_from("<II", data, at + 16 + 8 * i) for i in range(named + ids)]

    def leaf(at):
        while at & 0x80000000:
            at = entries(base + (at & 0x7FFFFFFF))[0][1]
        rva, size = struct.unpack_from("<II", data, base + at)
        return data[off(rva):off(rva) + size]

    types = dict(entries(base))
    icons = {i: leaf(p) for i, p in entries(base + (types[3] & 0x7FFFFFFF))}
    group = leaf(entries(base + (types[14] & 0x7FFFFFFF))[0][1])
    count = struct.unpack_from("<H", group, 4)[0]
    head, body, at = struct.pack("<HHH", 0, 1, count), b"", 6 + 16 * count
    for i in range(count):
        fields = group[6 + 14 * i:6 + 14 * i + 12]
        blob = icons[struct.unpack_from("<H", group, 6 + 14 * i + 12)[0]]
        head += fields[:8] + struct.pack("<II", len(blob), at)
        body += blob
        at += len(blob)
    return head + body


src, root, name = sys.argv[1:4]
data = open(src, "rb").read()
ico = Image.open(io.BytesIO(ico_from_exe(data) if data[:2] == b"MZ" else data))
best = max(ico.info["sizes"])
ico.size = best
big = ico.convert("RGBA")
for s in (256, 128, 64, 48):
    out = os.path.join(root, f"{s}x{s}", name + ".png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    (big if big.size == (s, s) else big.resize((s, s), Image.LANCZOS)).save(out)
print(f"Icon {name}: from {best[0]}x{best[1]}")
