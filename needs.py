#!/usr/bin/env python3
"""needs.py: show the command that installs the missing Linux packages. Exit 1: Moko cannot run.
Wine loads these libraries only while it runs, and often says nothing when one is missing."""
import ctypes
import importlib.util
import os
import shutil
import sys

INSTALL = ("sudo apt install", "sudo dnf install", "sudo pacman -S --needed", "sudo zypper install")

# The part, then its package for apt (Debian, Ubuntu, Mint), dnf (Fedora), pacman (Arch) and zypper (openSUSE).
# Moko runs without the parts after the empty line. They are for the icon, the menu entry, the uninstaller and the warnings.
PARTS = """
libvulkan.so.1           libvulkan1          vulkan-loader       vulkan-icd-loader   libvulkan1
libX11.so.6              libx11-6            libX11              libx11              libX11-6
libXext.so.6             libxext6            libXext             libxext             libXext6
libXcomposite.so.1       libxcomposite1      libXcomposite       libxcomposite       libXcomposite1
libXcursor.so.1          libxcursor1         libXcursor          libxcursor          libXcursor1
libXfixes.so.3           libxfixes3          libXfixes           libxfixes           libXfixes3
libXi.so.6               libxi6              libXi               libxi               libXi6
libXinerama.so.1         libxinerama1        libXinerama         libxinerama         libXinerama1
libXrandr.so.2           libxrandr2          libXrandr           libxrandr           libXrandr2
libXrender.so.1          libxrender1         libXrender          libxrender          libXrender1
libXxf86vm.so.1          libxxf86vm1         libXxf86vm          libxxf86vm          libXxf86vm1
libfreetype.so.6         libfreetype6        freetype            freetype2           libfreetype6
libfontconfig.so.1       libfontconfig1      fontconfig          fontconfig          libfontconfig1
libgnutls.so.30          libgnutls30t64      gnutls              gnutls              libgnutls30
pgrep                    procps              procps-ng           procps-ng           procps
xdg-user-dir             xdg-user-dirs       xdg-user-dirs       xdg-user-dirs       xdg-user-dirs

PIL                      python3-pil         python3-pillow      python-pillow       python3-Pillow
gio                      libglib2.0-bin      glib2               glib2               glib2-tools
update-mime-database     shared-mime-info    shared-mime-info    shared-mime-info    shared-mime-info
update-desktop-database  desktop-file-utils  desktop-file-utils  desktop-file-utils  desktop-file-utils
notify-send              libnotify-bin       libnotify           libnotify           libnotify-tools
"""


def is_there(part):
    if ".so." in part:
        try:
            ctypes.CDLL(part)
            return True
        except OSError:
            return False
    return bool(shutil.which(part) or (part == "PIL" and importlib.util.find_spec("PIL")))


if os.uname().machine != "x86_64":
    sys.exit("Moko needs a computer with an Intel or AMD processor (x86_64). This one is " + os.uname().machine + ".")
try:
    glibc = os.confstr("CS_GNU_LIBC_VERSION").split()[1]                    # "glibc 2.43"
except (ValueError, AttributeError):                                       # a Linux with another C library
    sys.exit("Moko cannot run on this Linux. Proton needs glibc, the C library of most Linux systems, and this one "
             "has another.")
if [int(n) for n in glibc.split(".")[:2]] < [2, 38]:
    sys.exit("This Linux is too old for Moko. Proton needs glibc 2.38, and this system has " + glibc + ".\n"
             "New enough are for example Ubuntu 24.04, Linux Mint 22, Debian 13 and Fedora 39, and all later versions.")

must, nice = ([line.split() for line in block.splitlines() if line] for block in PARTS.split("\n\n"))
missing_must, missing_nice = ([row for row in rows if not is_there(row[0])] for rows in (must, nice))
missing = missing_must + missing_nice
if missing:
    print("Your Linux does not have these parts yet: " + ", ".join(row[0] for row in missing))
    kind = next((i for i, command in enumerate(INSTALL) if shutil.which(command.split()[1])), None)
    if kind is None:
        print("Install them with the package manager of your Linux.")
    else:
        print("This command installs them:\n\n  " + INSTALL[kind] + " " + " ".join(row[kind + 1] for row in missing) + "\n")
if missing_must:
    print("Then start the installation again, with the same command as before.")
    sys.exit(1)
