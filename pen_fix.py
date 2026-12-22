#!/usr/bin/env python3
"""pen_fix.py PROTON_FOLDER SYSTEM32_FOLDER: work around two pen faults of Wine in its own copy.
The faults and their test: HOW-IT-WORKS.md, "Pen pressure: two faults in Wine"."""
import os
import struct
import sys

# Fault 1: Wine closes the pen device after one event, and the X server sends no more.

OLD = b"\0XCloseDevice\0"
NEW = b"\0XNoOp\0".ljust(len(OLD), b"\0")


def keep_pen_events(driver):
    with open(driver, "rb") as f:
        data = f.read()
    if data.count(OLD) == 0 and data.count(NEW) == 1:
        return "already there"
    if data.count(OLD) != 1:
        sys.exit("Pen fix: this Wine version looks different. Nothing was changed. The pen paints without pressure.")
    with open(driver + ".new", "wb") as f:      # a new file: never write through a link into Steam's own Proton
        f.write(data.replace(OLD, NEW))
    os.chmod(driver + ".new", os.stat(driver).st_mode & 0o777)
    os.replace(driver + ".new", driver)
    return "done"


# Fault 2: Wine finds no reader for pen events over the window of another program.

OPEN = ("WTOpenA", "WTOpenW")
REAL = "wintab32_wine"
TEXT, RDATA, BASE, ALIGN = 0x1000, 0x2000, 0x180000000, 0x200


def exports(dll):
    """Ordinal base, table size and [(name, index)] of the functions of a 64-bit library."""
    pe = struct.unpack_from("<I", dll, 0x3C)[0]
    if dll[pe:pe + 6] != b"PE\0\0\x64\x86":
        sys.exit("Pen fix: Wine's wintab32.dll is not a 64-bit library.")
    count, optional = struct.unpack_from("<H", dll, pe + 6)[0], struct.unpack_from("<H", dll, pe + 20)[0]
    sections = [struct.unpack_from("<4I", dll, pe + 24 + optional + 40 * i + 8) for i in range(count)]

    def at(rva):
        for size, start, raw_size, raw in sections:
            if start <= rva < start + max(size, raw_size):
                return raw + rva - start
        sys.exit("Pen fix: broken export table in Wine's wintab32.dll.")

    table = at(struct.unpack_from("<I", dll, pe + 24 + 112)[0])
    base, slots, names, _, name_rva, index_rva = struct.unpack_from("<6I", dll, table + 16)
    found = []
    for i in range(names):
        start = at(struct.unpack_from("<I", dll, at(name_rva) + 4 * i)[0])
        index = struct.unpack_from("<H", dll, at(index_rva) + 2 * i)[0]
        found.append((dll[start:dll.index(b"\0", start)].decode(), index))
    return base, slots, sorted(found)


PROLOG = bytes.fromhex("53 56 57"           # push rbx; push rsi; push rdi
                       "48 83 EC 30")       # sub  rsp, 30h
UNWIND = bytes([1, len(PROLOG), 4, 0, 7, 0x52, 3, 0x70, 2, 0x60, 1, 0x30])     # how Windows undoes these four steps


def open_code(at, process_of, this_process, real):
    """Machine code of one "open" function at address `at`. The other three are the addresses of import slots."""
    code = bytearray(PROLOG)

    def add(text):
        code.extend(bytes.fromhex(text))

    def call(slot):
        code.extend(b"\xFF\x15" + struct.pack("<i", slot - (at + len(code) + 6)))

    add("48 89 CB  48 89 D6  44 89 C7")     # rbx = window, rsi = context, edi = enable
    add("C7 44 24 28 00 00 00 00")          # process = 0
    add("48 8D 54 24 28")                   # rdx = &process
    call(process_of)                        # GetWindowThreadProcessId(window, &process)
    call(this_process)                      # GetCurrentProcessId()
    add("3B 44 24 28  74 11")               # our own window: jump over the next three lines (17 bytes)
    add("48 89 D9  48 89 F2  41 89 F8")     # window, context, enable
    call(real)                              # real_WTOpen(...)
    add("31 DB")                            # window = NULL
    add("48 89 D9  48 89 F2  41 89 F8")     # window, context, enable
    call(real)                              # return real_WTOpen(...)
    add("48 83 C4 30  5F 5E 5B  C3")
    return bytes(code)


def library(original):
    """A 64-bit Windows library, by the public Microsoft "PE Format" specification."""
    base, slots, names = exports(original)
    data = bytearray()                      # everything that is not code, at address RDATA

    def put(blob, align=1):
        data.extend(b"\0" * (-len(data) % align))
        data.extend(blob)
        return RDATA + len(data) - len(blob)

    # Imports
    imports = [("USER32.dll", ["GetWindowThreadProcessId"]), ("KERNEL32.dll", ["GetCurrentProcessId"]), (REAL + ".dll", OPEN)]
    directory = put(bytes(20 * (len(imports) + 1)), 8)
    slot = {}
    for i, (name, functions) in enumerate(imports):
        hints = [put(b"\0\0" + f.encode() + b"\0", 2) for f in functions]
        thunks = b"".join(struct.pack("<Q", h) for h in hints) + bytes(8)
        lookup, address, own = put(thunks, 8), put(thunks, 8), put(name.encode() + b"\0")
        slot.update({f: address + 8 * k for k, f in enumerate(functions)})
        struct.pack_into("<5I", data, directory - RDATA + 20 * i, lookup, 0, 0, own, address)

    # Code
    code, entry, runtime, unwind = bytearray(), {}, b"", put(UNWIND, 4)
    for f in OPEN:
        code.extend(b"\xCC" * (-len(code) % 16))
        entry[f] = TEXT + len(code)
        code.extend(open_code(entry[f], slot["GetWindowThreadProcessId"], slot["GetCurrentProcessId"], slot[f]))
        runtime += struct.pack("<3I", entry[f], TEXT + len(code), unwind)
    runtime_at = put(runtime, 4)

    # Exports: the same names and numbers as Wine's library. All but "open" are passed on by name.
    start = head = put(bytes(40), 4)
    functions, name_table = put(bytes(4 * slots), 4), put(bytes(4 * len(names)), 4)
    indexes, own_name = put(b"".join(struct.pack("<H", i) for _, i in names), 2), put(b"wintab32.dll\0")
    for i, (name, index) in enumerate(names):
        struct.pack_into("<I", data, name_table - RDATA + 4 * i, put(name.encode() + b"\0"))
        target = entry.get(name) or put(f"{REAL}.{name}".encode() + b"\0")
        struct.pack_into("<I", data, functions - RDATA + 4 * index, target)
    struct.pack_into("<10I", data, head - RDATA, 0, 0, 0, own_name, base, slots, len(names), functions, name_table, indexes)
    export_size = RDATA + len(data) - start

    # Headers
    def padded(blob):
        return bytes(blob) + bytes(-len(blob) % ALIGN)

    text_raw, data_raw = padded(code), padded(data)
    image = RDATA + (len(data) + 0xFFF & ~0xFFF)
    directories = [(0, 0)] * 16
    directories[0], directories[1], directories[3] = (head, export_size), (directory, 20 * (len(imports) + 1)), (runtime_at, len(runtime))
    optional = struct.pack("<HBBIIIIIQIIHHHHHHIIIIHHQQQQII", 0x20B, 14, 0, len(text_raw), len(data_raw), 0, 0, TEXT, BASE, 0x1000, ALIGN,
                           6, 0, 0, 0, 6, 0, 0, image, ALIGN * 2, 0, 2, 0x160, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    optional += b"".join(struct.pack("<II", *d) for d in directories)
    headers = b"MZ" + bytes(58) + struct.pack("<I", 0x80) + bytes(64)
    headers += b"PE\0\0" + struct.pack("<HHIIIHH", 0x8664, 2, 0, 0, 0, len(optional), 0x2022) + optional
    headers += struct.pack("<8s6IHHI", b".text", len(code), TEXT, len(text_raw), ALIGN * 2, 0, 0, 0, 0, 0x60000020)
    headers += struct.pack("<8s6IHHI", b".rdata", len(data), RDATA, len(data_raw), ALIGN * 2 + len(text_raw), 0, 0, 0, 0, 0x40000040)
    return headers + bytes(ALIGN * 2 - len(headers)) + text_raw + data_raw


def pen_for_other_windows(source, folder):
    with open(source, "rb") as f:
        original = f.read()
    for name, blob in ((REAL + ".dll", original), ("wintab32.dll", library(original))):
        path = os.path.join(folder, name)
        with open(path + ".new", "wb") as f:    # a new file, then a rename: never write through a link into Proton
            f.write(blob)
        os.replace(path + ".new", path)


def main():
    wine, system32 = os.path.join(sys.argv[1], "files/lib/wine"), sys.argv[2]
    state = keep_pen_events(os.path.join(wine, "x86_64-unix/winex11.so"))
    pen_for_other_windows(os.path.join(wine, "x86_64-windows/wintab32.dll"), system32)
    print("Pen fix:", state)


if __name__ == "__main__":
    main()
