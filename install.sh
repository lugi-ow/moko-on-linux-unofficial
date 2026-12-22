#!/usr/bin/env bash
# Install or repair Moko, the Windows painting app, on Linux: install.sh [--web] [SETUP_FILE]
# No root. How to use it: README.md. Reasons and numbers: HOW-IT-WORKS.md.
set -euo pipefail

HERE="$(dirname "$(readlink -f "$0")")"
SHARE="${MOKO_SHARE:-$HOME/.local/share}"                                   # menu entry, icon, file type
# MOKO_HOME=/path puts Moko into another folder. The menu entry knows this folder, so a later repair finds it alone.
known="$(sed -n 's|^Exec="\(.*\)/moko" .*|\1|p' "$SHARE/applications/moko.desktop" 2>/dev/null || true)"
M="${MOKO_HOME:-${known:-$HOME/.local/share/moko-wine}}"; M="$(realpath -m -- "$M")"
TESTED="1796831738 experimental-11.0-20261209-x86_64, 1797275376 GE-Proton11-19"   # the settings were tested on these
WEB="GE-Proton11-19"                                                        # the Proton from GitHub, and its checksum
WEB_SHA512="b50f3727df97500a25964e17325383498a9aab774851197cb08f78b3c4dd91a05b40b299b33816eb5dfbadabe8bb8ac988a1cd9890c9aef3c5c2eee596e71dc5"
LOG="$M/install.log"
U="$M/compat/pfx/drive_c/users/steamuser"
APP="$U/AppData/Local/Programs/Moko"
win_path() { printf 'Z:%s' "$(realpath -- "$1" | tr / '\\')"; }
say() { printf '%s\n' "$*"; }

# No silent stop: "told" is yes when the reason is already on the screen. Channel 3 is always the screen.
step="look at this Linux"; told=no; exec 3>&1
trap '[ "$told" = yes ] || printf "\n%s\n" "Stopped at this step: $step. Run the same command again. Details: $LOG" >&3' EXIT
trap 'exit 130' INT     # Ctrl+C: without a trap for it, bash ends at once and does not run the EXIT trap
stop() { told=yes; say "$*"; exit 1; }

command -v python3 >/dev/null || stop "Python 3 is missing. Install it first. Its package has the name python3, on Arch python."
python3 "$HERE/needs.py" || { told=yes; exit 1; }
python3 "$HERE/report.py" --card || true            # a warning when the graphics card or its driver is too old

# Moko runs in its own copy of Proton. There are two ways to get it:
#   from Steam   its tool "Proton Experimental", also in a Steam library on another drive
#   from GitHub  GE-Proton, when Steam does not have the tool or with --web. This way needs no Steam
# PROTON_DIR=/path bash install.sh ... takes another Proton.
step="look for Proton"
web=no; SETUP=""
for a in "$@"; do if [ "$a" = --web ]; then web=yes; else SETUP="$a"; fi; done
STEAM=""; SRC="${PROTON_DIR:-}"
for s in "$HOME/.steam/debian-installation" "$HOME/.steam/steam" "$HOME/.local/share/Steam" \
         "$HOME/snap/steam/common/.local/share/Steam" "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam"; do
  if [ ! -d "$s/steamapps" ]; then continue; fi
  STEAM="${STEAM:-$s}"
  while IFS= read -r lib; do
    if [ -z "$SRC" ] && [ -f "$lib/steamapps/common/Proton - Experimental/proton" ]; then SRC="$lib/steamapps/common/Proton - Experimental"; fi
  done < <(printf '%s\n' "$s"; grep -oP '"path"\s+"\K[^"]+' "$s/steamapps/libraryfolders.vdf" 2>/dev/null || true)
done
STEAM="${STEAM:-$M}"                                # Proton asks for a Steam folder. Any folder is good enough for it
# An older DXVK refuses one call of Moko, which then paints with the processor, without a message. The number: report.py
too_old() { [ "$(python3 "$HERE/report.py" --proton "$1")" = old ]; }
if [ -z "${PROTON_DIR:-}" ] && [ -n "$SRC" ]; then
  if [ $web = yes ]; then SRC=""
  elif too_old "$SRC"; then SRC=""; say "The Proton Experimental in Steam is too old for Moko. Start Steam one time to update it."; fi
fi

# The Moko setup file: the given one. When Moko is missing or incomplete, also the newest one in your Downloads folder.
step="look for the Moko setup file"
if [ -z "$SETUP" ] && { [ ! -f "$APP/Moko.exe" ] || [ ! -f "$APP/Uninstall Moko.exe" ]; }; then
  SETUP="$(bash "$HERE/moko" --setup-file)"
  [ -n "$SETUP" ] || stop "There is no Moko setup file in $(xdg-user-dir DOWNLOAD). First download the Windows version from the Moko website."
fi
[ -z "$SETUP" ] || [ -f "$SETUP" ] || stop "This file does not exist: $SETUP"
step="make the folder $M"
mkdir -p "$M"
: > "$LOG"

# 1. Launcher, its graphics-card helper, uninstaller
step="write the launcher"
install -m 755 "$HERE/moko" "$HERE/uninstall-moko" "$M/"
install -m 644 "$HERE/gpu_awake.py" "$HERE/shortcut_args.py" "$M/"

# 2. The private copy of Proton, so a Steam update cannot change or remove it. On btrfs a copy from Steam shares its
#    blocks with the one of Steam and takes almost no extra space. It gets its name only when it is complete.
step="get Proton"
download() {    # a download that stopped goes on where it was
  local file="$M/proton.tar.gz" url="https://github.com/GloriousEggroll/proton-ge-custom/releases/download/$WEB/$WEB-x86_64.tar.gz"
  right() { [ -f "$file" ] && [ "$(sha512sum < "$file")" = "$WEB_SHA512  -" ]; }
  if ! right; then
    if command -v curl >/dev/null; then curl -fL --retry 3 -C - -o "$file" "$url"
    elif command -v wget >/dev/null; then wget -c -O "$file" "$url"
    else stop "The download needs curl or wget. Install one of them. Then run the same command again."; fi \
      || stop "The download stopped. Run the same command again: it goes on where it was."
    right || { rm -f "$file"; stop "The download was damaged, so it is deleted. Run the same command again."; }
  fi
  say "Unpacking ..."
  tar -xzf "$file" -C "$M/proton.part" --strip-components=1
  rm -f "$file"
}
if [ ! -f "$M/proton/proton" ]; then
  [ ! -e "$M/proton" ] || stop "This folder is not a complete Proton. Move it to the trash, then run the same command again: $M/proton"
  [ -z "$SRC" ] || [ -f "$SRC/proton" ] || stop "This folder is not a Proton, because it has no file with the name proton: $SRC"
  if [ -e "$M/proton.part" ]; then find "$M/proton.part" -depth -delete; fi      # half a copy, from a run that was stopped
  mkdir -p "$M/proton.part"
  if [ -n "$SRC" ]; then say "Copying ${SRC##*/}, 1.5 GB ..."; cp -a --reflink=auto "$SRC/." "$M/proton.part/"
  else say "Downloading $WEB from GitHub, 600 MB ..."; download; fi
  mv -T "$M/proton.part" "$M/proton"
elif [ $web = yes ] && ! grep -qF "$WEB" "$M/proton/version"; then
  say "Moko has a Proton already, so --web changes nothing. To change it, move this folder to the trash first: $M/proton"
fi
say "Proton: $(cat "$M/proton/version")"
if too_old "$M/proton"; then
  say "CAREFUL: this Proton is too old. Moko will paint without your graphics card, and that is slow."
  say "To get a new one, move this folder to the trash. Then run the same command again: $M/proton"
elif [[ ", $TESTED, " != *", $(cat "$M/proton/version"), "* ]]; then
  say "Note: the settings were tested on another version ($TESTED). This is normal: Steam updates Proton often."
fi

# 3. Moko's own Windows folder, then its settings. Proton writes the file "version" when the folder is complete.
step="make the Windows folder of Moko"
windows() {    # run a Windows program. "run" also repairs the drive links C: and Z:
  STEAM_COMPAT_CLIENT_INSTALL_PATH="$STEAM" STEAM_COMPAT_DATA_PATH="$M/compat" PROTON_USE_WOW64=1 \
    WINEDEBUG=-all WINEDLLOVERRIDES="winemenubuilder.exe=d" python3 "$M/proton/proton" run "$@" >>"$LOG" 2>&1
}
if [ ! -f "$M/compat/version" ]; then
  mkdir -p "$M/compat"
  windows wineboot -u
  say "Windows folder made: $M/compat"
fi
python3 "$HERE/pen_fix.py" "$M/proton" "$M/compat/pfx/drive_c/windows/system32" || say "Moko works, but the pen has no pressure."
step="write the Wine settings"
windows regedit /S "$(win_path "$HERE/moko.reg")"
if [ -f "$M/my-settings.reg" ]; then windows regedit /S "$(win_path "$M/my-settings.reg")"; say "Your own Wine settings written"; fi
say "Wine settings written"

# 4. Moko itself
step="run the Moko setup"
if [ -n "$SETUP" ]; then
  if "$M/moko" --is-open; then stop "Moko is open. Close it, then run this again."; fi
  say "Moko setup: ${SETUP##*/}, SHA-256 $(sha256sum "$SETUP" | cut -c1-64)"
  "$M/moko" --install "$SETUP" >>"$LOG" || stop "The Moko setup did not finish. Run the same command again. Details: $LOG"
  [ -f "$APP/Moko.exe" ] || stop "The setup file did not install Moko. Is it the Windows version of Moko?"
  say "Moko installed"
fi

# 5. Moko sees your real folders. A picture that you save in Documents is then in your real Documents folder.
step="link your folders"
linked=""
link() {
  if [ ! -L "$U/$1" ]; then
    [ -d "$2" ] || return 0
    [ "$(realpath -- "$2")" != "$(realpath -- "$HOME")" ] || return 0    # xdg-user-dir gives the home folder for an unset folder
    if [ -n "$(find "$U/$1" ! -type d -print -quit 2>/dev/null)" ]; then
      say "$1 in the Windows folder of Moko holds files, so it is not linked: $U/$1"; return 0
    fi
    if [ -d "$U/$1" ]; then find "$U/$1" -depth -type d -delete; fi
    ln -s "$2" "$U/$1"
  fi
  linked="$linked $1"
}
link Documents "$(xdg-user-dir DOCUMENTS)"
link Pictures  "$(xdg-user-dir PICTURES)"
link Downloads "$(xdg-user-dir DOWNLOAD)"
link Music     "$(xdg-user-dir MUSIC)"
link Videos    "$(xdg-user-dir VIDEOS)"
link Desktop   "$(xdg-user-dir DESKTOP)"
say "Folders linked:${linked:- none}"

# 6. Menu entry, icon, .moko file type
step="make the menu entry"
if ! python3 -c 'import PIL' 2>/dev/null; then
  say "Moko has no icon yet. Use the command at the top of this text. Then run install.sh again."
elif ! { python3 "$HERE/exe_icon.py" "$APP/Moko.exe" "$SHARE/icons/hicolor" apps/moko &&
         python3 "$HERE/exe_icon.py" "$APP/resources/moko-document.ico" "$SHARE/icons/hicolor" mimetypes/application-x-moko; } >>"$LOG" 2>&1; then
  say "No icon: this version of Moko keeps it in another place. Moko works without it."
fi
mkdir -p "$SHARE/applications" "$SHARE/mime/packages"
entry="$(cat "$HERE/moko.desktop")"
printf '%s\n' "${entry//@MOKO@/"$M/moko"}" > "$SHARE/applications/moko.desktop"
cp "$HERE/moko-mime.xml" "$SHARE/mime/packages/moko.xml"
if [ "$SHARE" = "$HOME/.local/share" ]; then
  { update-mime-database "$SHARE/mime"; update-desktop-database "$SHARE/applications"; kbuildsycoca6 || kbuildsycoca5; } >>"$LOG" 2>&1 || true
fi

told=yes
if "$M/moko" --is-open; then say "Done. Moko is open. Close it and start it again."
else say "Done. Start Moko from the application menu. It is under Graphics."; fi
