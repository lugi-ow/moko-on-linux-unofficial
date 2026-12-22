#!/usr/bin/env python3
"""report.py [--card]: what a person or an AI must know to help with Moko here. It changes nothing.
--card prints only a warning when Moko cannot use the graphics card. No names, no home path."""
import ctypes
import glob
import json
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True                  # no __pycache__ in the guide folder
from gpu_awake import SWITCH, last_start, moko_windows    # noqa: E402  one home for the log and the open Moko
from pen_fix import NEW, REAL                             # noqa: E402  one home for the marks of the pen repair
HOME = os.path.expanduser("~")
DXVK = (3, 2, 1)
# The lowest drivers for DXVK 3.2.1: https://github.com/doitsujin/dxvk/wiki/Driver-support, 2026-12
NEED = {"NVIDIA": (575, 51), "NVK": (25, 1), "AMD": (25, 0), "Intel": (25, 1)}       # NVK is the free NVIDIA driver
DRIVER = {"NVIDIA": "NVIDIA driver", "NVK": "Mesa", "AMD": "Mesa", "Intel": "Mesa", "AMDVLK": "AMDVLK"}
# Functions that DXVK 3.2.1 asks from each card. Intel chips from before 2015 lack the third one, with any driver
FUNCTIONS = {"VK_EXT_depth_clip_enable", "VK_EXT_robustness2", "VK_KHR_load_store_op_none", "VK_KHR_maintenance5", "VK_KHR_maintenance6"}


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def moko_folder():
    """MOKO_HOME, or the folder that the menu entry starts, or the normal one. install.sh looks in the same order."""
    share = os.environ.get("MOKO_SHARE") or HOME + "/.local/share"
    entry = re.search(r'^Exec="(.*)/moko" ', read(share + "/applications/moko.desktop"), re.M)
    return os.path.realpath(os.environ.get("MOKO_HOME") or (entry[1] if entry else HOME + "/.local/share/moko-wine"))


M = moko_folder()
WINDOWS = M + "/compat/pfx/drive_c"
PROFILE = WINDOWS + "/users/steamuser/AppData/Roaming/Mokobrush"


def dots(version):
    return ".".join(str(n) for n in version)


def driver_of(vendor, driver):
    """The maker and the driver version of a card, from the numbers of its Vulkan driver."""
    maker, version = {0x10DE: "NVK", 0x1002: "AMD", 0x8086: "Intel"}.get(vendor, ""), (driver >> 22, driver >> 12 & 0x3FF)
    if vendor == 0x10DE and driver >> 22 > 100:              # NVIDIA's own driver packs its number in another way
        maker, version = "NVIDIA", (driver >> 22, driver >> 14 & 0xFF)
    if vendor == 0x1002 and driver >> 22 < 13:               # AMD's own drivers (AMDVLK, AMDGPU-PRO) count from 2.0, Mesa from 13.0
        maker = "AMDVLK"
    return maker, version


def cards():
    """The graphics cards that have a Vulkan driver: (name, maker, driver version, Vulkan version, missing functions)."""
    class Create(ctypes.Structure):                              # VkInstanceCreateInfo
        _fields_ = [("type", ctypes.c_uint), ("next", ctypes.c_void_p), ("flags", ctypes.c_uint), ("app", ctypes.c_void_p),
                    ("layers", ctypes.c_uint), ("layer_names", ctypes.c_void_p),
                    ("extensions", ctypes.c_uint), ("extension_names", ctypes.c_void_p)]
    try:
        vulkan = ctypes.CDLL("libvulkan.so.1")
    except OSError:
        return []
    instance, count = ctypes.c_void_p(), ctypes.c_uint()
    if vulkan.vkCreateInstance(ctypes.byref(Create(type=1)), None, ctypes.byref(instance)) != 0:
        return []
    vulkan.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), None)
    devices = (ctypes.c_void_p * count.value)()
    vulkan.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), devices)
    found = []
    for device in map(ctypes.c_void_p, devices):
        raw = ctypes.create_string_buffer(2048)                  # VkPhysicalDeviceProperties
        vulkan.vkGetPhysicalDeviceProperties(device, raw)
        api, driver, vendor, _, kind = struct.unpack_from("<5I", raw)
        if kind == 4:                                            # llvmpipe: a program that plays a card
            continue
        maker, version = driver_of(vendor, driver)
        vulkan.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(count), None)
        text = ctypes.create_string_buffer(260 * count.value)    # VkExtensionProperties: a name of 256 letters, a version
        vulkan.vkEnumerateDeviceExtensionProperties(device, None, ctypes.byref(count), text)
        offers = {text.raw[i:i + 256].split(b"\0")[0].decode() for i in range(0, len(text), 260)}
        found.append((raw.raw[20:276].split(b"\0")[0].decode("utf-8", "replace"), maker, version,
                      (api >> 22 & 0x7F, api >> 12 & 0x3FF), FUNCTIONS - offers))
    return found


def fault(card):
    """Why Moko cannot use this card, or nothing."""
    _, maker, version, vulkan, missing = card
    if maker == "AMDVLK":                                    # not on the list of DXVK
        return f"OTHER DRIVER, DXVK supports only {DRIVER['AMD']} {dots(NEED['AMD'])} or later on AMD cards"
    if maker in NEED and version < NEED[maker]:
        return f"DRIVER TOO OLD, Moko needs {DRIVER[maker]} {dots(NEED[maker])} or later"
    if vulkan < (1, 3) or missing:
        return "CARD TOO OLD, a newer driver does not help"
    return ""


def card_warning(found):
    if any(not fault(card) for card in found):
        return ""
    why = [f"{card[0]}: {fault(card)}." for card in found] or ["Linux finds no Vulkan driver for a graphics card. Install the driver of your card."]
    return "CAREFUL: Moko will paint with the processor, and that is slow. " + " ".join(why)


def dxvk_of(proton):
    """The DXVK version of a Proton folder, or () when its version file does not tell it."""
    m = re.search(r"\(v(\d+(?:\.\d+)*)", read(proton + "/files/lib/wine/dxvk/version"))
    return tuple(int(n) for n in m[1].split(".")) if m else ()


def proton_verdict(proton):
    """new, old or unknown: Moko paints on the card only with DXVK 3.2.1 or later (HOW-IT-WORKS.md)."""
    version = dxvk_of(proton)
    return "unknown" if not version else "new" if version >= DXVK else "old"


def pens():
    """The tablets that Linux sees now: input devices that have a pen (BTN_TOOL_PEN, number 320)."""
    found = []
    for folder in glob.glob("/sys/class/input/event*/device"):
        keys = 0
        for word in read(folder + "/capabilities/key").split():
            keys = keys << 64 | int(word, 16)
        if keys >> 320 & 1:
            found.append(read(folder + "/name").strip())
    return sorted(set(found))


def graphics_mode():
    """The choice in Moko: Edit > Preferences > Graphics compatibility > Graphics mode."""
    try:
        return json.loads(read(PROFILE + "/settings.json")).get("graphicsCompatibility", "normal")
    except (ValueError, AttributeError):
        return "normal"


def row(name, text):
    print(f"{name:15s}{text}".replace(HOME, "~"))


def main():
    if sys.argv[1:2] == ["--proton"]:                       # install.sh asks this for each Proton
        print(proton_verdict(sys.argv[2]))
        return
    found = cards()
    if "--card" in sys.argv:
        warning = card_warning(found)
        print(warning, end="\n" if warning else "")
        return
    print("Report about Moko on this computer. Paste all of it.\n")
    name = re.search(r'^PRETTY_NAME="?([^"\n]+)', read("/etc/os-release"), re.M)
    row("System", f"{name[1] if name else 'unknown'}, kernel {os.uname().release}, {os.confstr('CS_GNU_LIBC_VERSION')}")
    row("Desktop", f"{os.environ.get('XDG_CURRENT_DESKTOP', 'unknown')}, {os.environ.get('XDG_SESSION_TYPE', 'unknown')}")
    screens = [read(s[:-6] + "modes").split("\n")[0] for s in glob.glob("/sys/class/drm/*/status") if read(s).strip() == "connected"]
    row("Screens", ", ".join(screens) or "unknown")
    parts = subprocess.run([sys.executable, HERE + "/needs.py"], capture_output=True, text=True, check=False)
    row("Linux parts", " ".join((parts.stdout + parts.stderr).split()) or "all there")
    for card in found:
        row("Graphics card", f"{card[0]}, {DRIVER.get(card[1], 'driver')} {dots(card[2])}, Vulkan {dots(card[3])}: "
                             f"{fault(card) or 'new enough'}")
    if not found:
        row("Graphics card", "NONE with a Vulkan driver")
    row("Tablets", ", ".join(pens()) or "none now. Is the tablet on and connected?")

    print()
    if not os.path.isdir(M + "/proton"):
        row("Moko", "not installed. install.sh installs it")
        return
    verdict = {"new": "new enough", "old": "TOO OLD, Moko needs DXVK " + dots(DXVK), "unknown": "cannot check it"}
    row("Proton", f"{read(M + '/proton/version').strip()}, DXVK {dots(dxvk_of(M + '/proton')) or 'unknown'}: "
                  f"{verdict[proton_verdict(M + '/proton')]}")
    try:
        with open(M + "/proton/files/lib/wine/x86_64-unix/winex11.so", "rb") as f:
            repaired = NEW in f.read() and os.path.exists(f"{WINDOWS}/windows/system32/{REAL}.dll")
    except OSError:
        repaired = False
    row("Pen repair", "there" if repaired else "MISSING. Run install.sh again")
    own = [f for f in ("my-settings.sh", "my-settings.reg") if os.path.exists(f"{M}/{f}")]
    row("Own settings", ", ".join(own) or "none")
    now = moko_windows(M)
    state = "closed" if not now else "open" if all(SWITCH in line for line in now) else "open WITHOUT its start switches"
    facts = last_start(read(PROFILE + "/logs/app.log").splitlines())
    if not os.path.exists(WINDOWS + "/users/steamuser/AppData/Local/Programs/Moko/Moko.exe"):
        row("Moko", "the program is missing. Run install.sh again")
        return
    row("Moko", f"{facts['version'] or 'never started'}, {state}")
    if not facts["version"]:
        return
    row("Last start", f"{facts['time']} UTC, paints with {facts['card'] or 'nothing yet, or the log does not say it'}")
    row("Graphics mode", {"normal": "Normal", "safe": "Safe", "software": "Software (slow). Moko does not use the card"}.get(graphics_mode(), "unknown"))
    pen = [p for p, eraser in facts["pen"] if not eraser]
    row("Pen lines", f"{len(pen)} with the pen, {len(facts['pen']) - len(pen)} with the eraser end"
                     + (f", strongest pressure {max(p for p, _ in facts['pen']):.0%}" if facts["pen"] else "")
                     + " (Moko logs only the first 24 after a start)")
    for text in sorted(set(facts["errors"])):
        row("Log", text)


if __name__ == "__main__":
    main()
