#!/usr/bin/env python3
"""gpu_awake.py COMMAND [ARGS...]: start Moko, keep an NVIDIA card awake, and watch for two faults.
Reasons and numbers: HOW-IT-WORKS.md, "The NVIDIA card stays awake"."""
import ctypes
import fcntl
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

MAXIMUM = 1                       # NVML_POWER_MIZER_MODE_PREFER_MAXIMUM_PERFORMANCE
GRACE = 30                        # seconds without Moko before the switch is let go: an update restarts Moko
PROGRAM = b"\\Programs\\Moko\\Moko.exe"
SWITCH = b"--use-webgpu-adapter"  # every right start of Moko has it, see the file "moko"
PROCESSOR, CHOSEN = "the processor", "the processor, as chosen in Moko (Graphics mode: Software)"
WEBGPU = re.compile(r'"topic":"webgpu","state":"([\w-]+)"(?:,"vendor":"(\w*)")?')
HERE = os.path.dirname(os.path.realpath(__file__))     # the Moko folder: install.sh puts this file there
LOG = os.path.join(HERE, "compat/pfx/drive_c/users/steamuser/AppData/Roaming/Mokobrush/logs/app.log")


class Modes(ctypes.Structure):
    _fields_ = [("current", ctypes.c_uint), ("wanted", ctypes.c_uint), ("supported", ctypes.c_uint)]


def open_card():
    """A function that asks the driver for full clocks; without an NVIDIA card it does nothing."""
    if os.environ.get("MOKO_GPU_AWAKE") == "no":     # for a laptop on battery: write it into my-settings.sh
        return lambda: None
    try:
        nvml, handle = ctypes.CDLL("libnvidia-ml.so.1"), ctypes.c_void_p()
        ask = nvml.nvmlDeviceSetPowerMizerMode_v1
        nvml.nvmlInit_v2()
        nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle))
        return lambda: ask(handle, ctypes.byref(Modes(0, MAXIMUM, 0)))
    except (OSError, AttributeError):
        return lambda: None


def moko_windows(folder=HERE):
    """The command lines of the Moko programs that run from this Moko folder (not of the helper programs inside
    Moko, "--type=..."). A test installation and the Moko of another user do not count."""
    found, mine = [], f"STEAM_COMPAT_DATA_PATH={folder}/compat\0".encode()
    for path in glob.glob("/proc/[0-9]*"):
        try:
            with open(path + "/cmdline", "rb") as f:
                line = f.read()
            if line[:2] == b"C:" and PROGRAM in line and b"--type=" not in line:
                with open(path + "/environ", "rb") as f:
                    if mine in f.read():
                        found.append(line)
        except OSError:
            continue
    return found


def log_end():
    """Where the log ends now: (file number, size). New lines are the ones after it."""
    try:
        status = os.stat(LOG)
        return status.st_ino, status.st_size
    except OSError:
        return None, 0


def new_log_lines(at):
    """The complete lines that Moko wrote into its log since `at`, and where the next look starts."""
    try:
        with open(LOG, "rb") as f:
            status = os.fstat(f.fileno())
            same = at[0] == status.st_ino and at[1] <= status.st_size
            f.seek(at[1] if same else 0)                      # Moko can start a new log file
            start, text = f.tell(), f.read()
    except OSError:
        return b"", at
    text = text[:text.rfind(b"\n") + 1]
    return text, (status.st_ino, start + len(text))


def painter(state, maker):
    """Who paints, by the WebGPU state of a start in Moko's log: ready (with the maker of the card; empty for llvmpipe,
    a program that plays a card) or software-mode. Each other state, for example no-adapter, means: no card."""
    if state == "ready":
        return maker or PROCESSOR + " (llvmpipe)"
    return CHOSEN if state == "software-mode" else f"{PROCESSOR} (WebGPU: {state})"


def last_start(lines):
    """What Moko wrote into its log since its last start: version, time, who paints, pen lines, errors."""
    facts = dict(version="", time="", card="", pen=[], errors=[])
    for line in lines:
        try:
            entry = json.loads(line)
            kind, text = entry["kind"], str(entry["detail"])
        except (ValueError, KeyError, TypeError):
            continue
        if kind == "build":
            m = re.search(r'"version":"([^"]+)"', text)
            facts = dict(version=m[1] if m else "", time=str(entry.get("time", ""))[:16].replace("T", " "), card="",
                         pen=[], errors=[])
        m = WEBGPU.search(text)
        if m:
            facts["card"] = painter(m[1], m[2])
        elif '"stage":"backend-cpu"' in text and not facts["card"]:     # Moko chose the processor, the state is lost
            facts["card"] = PROCESSOR
        m = re.search(r"packets=(\d+) .*pressure=([\d.]+) tilt=\d eraser=(\d)", text) if kind == "tablet" else None
        if m and int(m[1]) > 1:
            facts["pen"].append((float(m[2]), m[3] == "1"))
        m = re.search(r'"event":"update-error","code":"(\w+)"', text)
        if m:
            facts["errors"].append("an update failed: " + m[1])
    return facts


def card_lost(card):
    """True when Moko paints with the processor, and the user did not choose that in Moko."""
    return card.startswith(PROCESSOR) and card != CHOSEN


def tell(title, text):
    try:
        subprocess.run(["notify-send", "-a", "Moko", "-u", "critical", title, text], check=False)
    except OSError:
        pass                      # no notify-send on this computer


def main():
    # One helper for each Moko folder. A second start (a double-click on a file while Moko is open) only passes the
    # file on.
    name = "moko-gpu-awake-" + hashlib.sha1(HERE.encode()).hexdigest()[:12] + ".lock"
    try:
        lock = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), name), "w")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:                   # another helper runs, or there is no place for the lock: start Moko alone
        os.execvp(sys.argv[1], sys.argv[1:])

    wake = open_card()
    wake()
    log_at, this_start = log_end(), []
    moko = subprocess.Popen(sys.argv[1:])
    last_seen = time.monotonic()
    switches_told = card_told = False
    while time.monotonic() - last_seen < GRACE:
        time.sleep(3)
        wake()                        # the driver dropped a single request after some minutes, so ask again and again
        windows = moko_windows()
        if moko.poll() is None or windows:
            last_seen = time.monotonic()
        # An update can start Moko without our start switches. Then undo and opened files go wrong.
        if not switches_told and any(SWITCH not in line for line in windows):
            switches_told = True
            tell("Moko runs without its Linux settings", "Do not paint now. Close Moko and start it again from the menu.")
        # When Moko cannot use the graphics card, it paints with the processor and writes that only into its log.
        text, log_at = new_log_lines(log_at)
        this_start = (this_start + text.decode("utf-8", "replace").splitlines())[-2000:]
        if text and not card_told and card_lost(last_start(this_start)["card"]):
            card_told = True
            tell("Moko cannot use your graphics card", "The brush will be slow. Look for this message in the guide.")
    sys.exit(moko.returncode)


if __name__ == "__main__":
    main()
