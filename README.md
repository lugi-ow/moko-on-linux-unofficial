# Moko on Linux (unofficial)

[Moko](https://cubebrush.co/moko) is a painting app for Windows and macOS. This program installs the Windows version of Moko on
Linux via a Proton wrapper. This project makes sure your graphics card, pen pressure and updates (hopefully) work. You paste a few commands, and the scripts do the rest.

![Moko on Linux](images/moko-on-linux.jpg)

This is NOT a project of Cubebrush, the maker of Moko. There are no Moko files here. If something breaks on
Linux, do not report it to them. It changes no internal files of Moko.

Warning: Fully vibe-coded. 

## In short

1. Look at [what you need](#you-need).
2. [Install Moko](#install): with commands only, with Steam, or with your AI.
3. [Turn on pen pressure](#turn-on-pen-pressure). Then paint.

A problem? Look in [If something is wrong](#if-something-is-wrong).

## You need

- A Moko license, or the free trial of 60 days
- A Linux system from 2024 or later. I use Kubuntu 26.04. Other systems were tested in containers, and are listed in [Which Linux](#which-linux)
- A graphics card with a new driver. NVIDIA: 575 or later. AMD: Mesa 25.0 or later. Intel: Mesa 25.1 or later. The script
  warns you when Moko cannot use your card
- 4 GB of free disk space during the installation. After it, 2.7 GB stays in use. [Why so much](HOW-IT-WORKS.md#disk-space)
- The program `git`. Many systems have it. If yours does not, install the package `git`

I tested this on one computer, with an NVIDIA card. I did not test AMD or Intel cards, or laptops with two graphics chips.
The pen works with a Wacom Intuos Pro M over Bluetooth: pressure, tilt and the eraser.

## Install

Moko needs Proton, a program that runs Windows apps on Linux. Choose one way to get it:

| Way | Take it when | Proton comes from |
|---|---|---|
| [A: with commands only](#way-a-with-commands-only) | You do not use Steam. This way is the simplest | The GE-Proton project on GitHub, 600 MB |
| [B: with Steam](#way-b-with-steam) | You use Steam already | Steam: `Proton Experimental` |

I paint with way B every day. With way A, I ran a simple test session.
You can also point your AI agent at this repo and they will walk you through.

### Way A: with commands only

1. Download the Windows version of Moko from the [Moko website](https://cubebrush.co/moko). Leave the file in your `Downloads`
   folder.
2. Open a terminal, the app for commands. On Kubuntu, its name is `Konsole`. On other systems, search for `terminal` in the
   application menu.
3. Paste this command and press `Enter`. It downloads the scripts of this guide. To paste in a terminal, press `Ctrl+Shift+V`.
   ```bash
   git clone https://github.com/lugi-ow/moko-on-linux-unofficial.git ~/Downloads/moko-on-linux
   ```
4. Paste this command and press `Enter`. Do not put `sudo` in front of it. It gets Proton and installs Moko. It also accepts
   the license agreement of Moko. That agreement names computers with Windows or Mac, not Linux.
   ```bash
   bash ~/Downloads/moko-on-linux/install.sh
   ```
   This can take a minute or two. With way A, add the time to download 600 MB. Then look at what the script showed:
   - A command that starts with `sudo`: run that command. It asks for your password. The terminal does not show the password
     while you type it. Then run the command of step 4 again.
   - A last line that starts with `Done.`: Moko is installed.
   - Something else: run the command of step 4 again. It goes on where it stopped.
5. Open the application menu. Start `Moko`. It is under `Graphics`.
6. Sign in. Moko opens your web browser for this. The sign-in window has a button to read the license agreement.
7. [Turn on pen pressure](#turn-on-pen-pressure) (explained later).

**Keep the folder `moko-on-linux` in `Downloads`.** A repair and an update of this guide need it.

### Way B: with Steam

1. In Steam, open `Library`.
2. Open the filter list above your games. Select `Tools`.
3. Click `Proton Experimental`. Click `Install`. Wait for the end of the download. It takes about 1.5 GB more disk space.
4. Do all steps of [way A](#way-a-with-commands-only). The script finds the Proton of Steam and copies it.

After the installation, Moko also runs without Steam. A Steam update does not change it.


## Turn on pen pressure

1. In Moko, click `Edit`. Click `Preferences`.
2. Open `Pen tablet`.
3. Set `Tablet input` to `WinTab (experimental)`.

The other choice, `Windows Ink`, does not work on Linux.

## Update

**Moko** downloads a new version in the background. Click `Restart Moko and update` when Moko offers it. Wait half a minute
after a start before you click it. I could not test a real update: in December 2026, Moko had only one version, 1.0.0.

If an update fails: download the new version from the Moko website. Close Moko. Then run this command:

```bash
~/.local/share/moko-wine/moko --install
```

**This guide** might get fixes from time to time. To get them, close Moko and run these two commands. Your sign-in, brushes and
settings stay.

```bash
git -C ~/Downloads/moko-on-linux pull
```

```bash
bash ~/Downloads/moko-on-linux/install.sh
```

## Repair

Moko does not start, or it looks strange after a change? Close Moko. Then run this command:

```bash
bash ~/Downloads/moko-on-linux/install.sh
```

It writes the scripts and the settings again. Your sign-in, brushes and pictures stay.

## Uninstall

1. In your Moko account, remove this computer from the device list. Your license covers two computers.
2. Close Moko.
3. Run this command.
   ```bash
   bash ~/.local/share/moko-wine/uninstall-moko
   ```
4. If the script shows the word `CAREFUL`, type `no`. Copy the files in its list to your own folders. They are in the hidden
   folder `.local`. In the file manager, `Ctrl+H` shows it. Then run the command again. The same list comes again.
5. Type `yes`.

Moko, its settings and its brushes go to the trash. Your pictures stay where they are.

## If something is wrong

| What you see | What to do |
|---|---|
| The terminal does not know `git` | Install it. Ubuntu, Linux Mint, Debian: `sudo apt install git`. Fedora: `sudo dnf install git`. Arch: `sudo pacman -S git`. openSUSE: `sudo zypper install git`. Then do step 3 of way A again |
| `Your Linux does not have these parts yet` | Run the command that the script shows. Then run the command of way A, step 4 again |
| `This Linux is too old for Moko` | Proton needs a newer system. Look in [Which Linux](#which-linux) |
| The last line of `install.sh` does not start with `Done.` | Read the last line. Then run the same command again. It goes on where it stopped |
| The pen paints without pressure | Set `Tablet input` to `WinTab (experimental)`. If that does not help, do the [repair](#repair) and read all lines that it shows |
| The line `Moko works, but the pen has no pressure` | The Proton of your Steam is newer than this guide. Close Moko. Run `gio trash ~/.local/share/moko-wine/proton`. Then run `bash ~/Downloads/moko-on-linux/install.sh --web` two times. The first run downloads the Proton that I use for tests, and the second run repairs the pen |
| The message `Moko runs without its Linux settings`, or a white window | Close Moko. Start it from the application menu |
| The message `Moko cannot use your graphics card`, or a very slow brush | Look in [A slow brush](#a-slow-brush) |
| Moko does not start, or it looks strange after a change | Do the [repair](#repair) |
| Something else | Run `python3 ~/Downloads/moko-on-linux/report.py`. Give its text to the person or the AI that helps you. It shows no user name and no home folder path |

### A slow brush

Run this command. Then look at the line `Graphics card` in its text.

```bash
python3 ~/Downloads/moko-on-linux/report.py
```

| The line says | What to do |
|---|---|
| `new enough` | Your driver is good. Maybe another program fills the memory of the graphics card, for example a local AI model. Close that program. Close Moko. Start it from the application menu |
| `DRIVER TOO OLD` or `NONE` | Install a newer driver. NVIDIA: 575 or later. For a GTX 900 or GTX 10 card, for example a GTX 1060, take 580: it is the last driver for these cards. AMD or Intel: the package is `mesa-vulkan-drivers`. On Arch it is `vulkan-radeon` or `vulkan-intel`. On openSUSE it is `libvulkan_radeon` or `libvulkan_intel`. Then restart the computer |
| `CARD TOO OLD` | No driver helps. Moko works with this card, but it stays slow |
| `OTHER DRIVER` | Your AMD card uses a driver of AMD. Remove that driver, then Linux uses Mesa. I did not test this |

## Which Linux

| System | What I tested |
|---|---|
| Kubuntu 26.04 | Everything, on a real desktop |
| Ubuntu 26.04, Ubuntu 24.04, Fedora 45, Arch Linux, openSUSE Tumbleweed | Way A: Moko installs, starts and uses the graphics card. Each one was a small test system without a desktop, with the NVIDIA driver 595 of my computer. I did not paint there |
| Debian 13 | Way A, as in the row above. But the NVIDIA driver of Debian 13 (550) and its Mesa for Intel (25.0) are too old. Install newer ones first. For Mesa, `trixie-backports` has one |
| Linux Mint 22 | Not tested. It has the same base as Ubuntu 24.04 |
| Bazzite, SteamOS, Fedora Silverblue | Not tested |
| Ubuntu 22.04, Linux Mint 21, Debian 12 and older | Too old for Proton. The script tells you this and changes nothing |

When your system lacks a part, the script shows the command that installs it.

## Good to know

- While Moko is open, your NVIDIA card stays fully awake. This keeps the brush fast.
- That uses about 25 watts more power (measured with an RTX 3060). Close Moko when you do not paint.
- Everything is in your home folder. Outside of it are only the packages that the script asked for.
- In Moko, Documents, Pictures, Downloads, Music, Videos and Desktop are your real folders. All your other files are under `Z:`.
- Do you want way A, but Steam has Proton Experimental? Add `--web` at the end of the command of step 4.
- [HOW-IT-WORKS.md](HOW-IT-WORKS.md) explains each setting, with numbers. You do not need it to paint.

The scripts and pages have the [MIT license](LICENSE). The picture does not: it shows my drawing in the window of Moko.
Moko and the Moko logo are marks of Cubebrush, LLC.
