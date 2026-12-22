#!/usr/bin/env python3
"""shortcut_args.py FILE.lnk [ARGS]: show or set the arguments of a Windows shortcut (MS-SHLLINK).
After an update, Moko's setup starts Moko through such a shortcut: it must carry the switches."""
import os
import struct
import sys

HAS_ID_LIST, HAS_LINK_INFO, HAS_ARGUMENTS, IS_UNICODE = 0x01, 0x02, 0x20, 0x80
STRINGS = (0x04, 0x08, 0x10, HAS_ARGUMENTS, 0x40)       # name, relative path, folder, arguments, icon

path = sys.argv[1]
data = open(path, "rb").read()
if data[:4] != b"\x4c\0\0\0":
    sys.exit("not a Windows shortcut: " + path)
flags = struct.unpack_from("<I", data, 20)[0]
at = 76                     # after the header: an optional ID list, optional link info, then STRINGS
if flags & HAS_ID_LIST:
    at += 2 + struct.unpack_from("<H", data, at)[0]
if flags & HAS_LINK_INFO:
    at += struct.unpack_from("<I", data, at)[0]
width, codec = (2, "utf-16-le") if flags & IS_UNICODE else (1, "cp1252")
for bit in STRINGS:
    if bit == HAS_ARGUMENTS:
        break
    if flags & bit:
        at += 2 + width * struct.unpack_from("<H", data, at)[0]
now, end = "", at
if flags & HAS_ARGUMENTS:
    end = at + 2 + width * struct.unpack_from("<H", data, at)[0]
    now = data[at + 2:end].decode(codec).rstrip("\0")          # Wine writes the strings with a closing zero
if len(sys.argv) > 2 and now != sys.argv[2]:
    now = sys.argv[2]
    text = (now + "\0").encode(codec)
    data = (data[:20] + struct.pack("<I", flags | HAS_ARGUMENTS) + data[24:at]
            + struct.pack("<H", len(text) // width) + text + data[end:])    # the count is in UTF-16 units
    with open(path + ".new", "wb") as f:         # a new file, then a rename: a stop cannot leave half a shortcut
        f.write(data)
    os.replace(path + ".new", path)
print("shortcut arguments:", now or "none")
