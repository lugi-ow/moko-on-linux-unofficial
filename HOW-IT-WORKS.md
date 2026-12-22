# How Moko runs on Linux: settings, reasons, numbers

State of December 2026, Moko 1.0.0. This page is for people who want to know why a setting exists, or who want to repair
something. You do not need it to paint.

**Short answer.** Moko has no Linux version. The Windows version runs through a private copy of Proton, the build of
Wine for Steam games. Five start switches make it fast and correct. A small set of Wine settings repairs the setup, the window, the text
and the colors. One script repairs two pen faults of Wine. Nothing changes a file of Moko, and nothing needs root.

## Tested on one computer

| Part | Value |
|---|---|
| System | Kubuntu 26.04.1, kernel 7.0, KDE Plasma 6.6.7 on Wayland |
| Processor, graphics card | Intel i7-10700K, NVIDIA RTX 3060, driver 595.112.07 |
| Screen | One screen, 2560 × 1440, 165 Hz, scale 100 % |
| Proton | Proton Experimental `experimental-11.0-20261209` (Wine 11.0). `GE-Proton11-19` only where this page names it |
| Steam | The `.deb` package `steam-installer` of Ubuntu |
| Moko | 1.0.0, setup file SHA-256 `6d6952e088225bc3419a9257df38009d3286dcee9d9b267fbb7d9f561e47208e` |
| Pen | Wacom Intuos Pro M over Bluetooth. The numbers under "Results" come from a virtual pen |

**Not tested:** AMD and Intel graphics cards, laptops with two graphics chips, the desktops of other Linux systems, an X11
session, Steam from Snap or Flatpak, more than one screen, a scaled screen, PSD files.

## Results

A test program moved a virtual mouse or pen over the real screen and read the picture of the Moko window.

| What | Result |
|---|---|
| Brush, 20 px: how far the line is behind the mouse | 7 ms, at worst 15 ms, 162 pictures a second |
| Brush, 400 px | 13 ms, at worst 44 ms, 161 pictures a second |
| Pen stroke with pressure | 18 ms, at worst 26 ms, 156 pictures a second |
| Buttons that light up late or never when the mouse moves over them | 0 of 20 |
| The same test without the start switches | 8 of 10 tool buttons late, 5 of 10 menu lines never |
| Click on a tool until its options show | 36 ms, at worst 96 ms |
| First window after a start | 2.5 s |

Layers, colors, selection, fill, eyedropper, transform, zoom, undo, save, open and PNG export work. A double-click on a
`.moko` file opens it, and a second file opens as a tab.

## Two ways to Proton

`install.sh` copies `Proton Experimental` when Steam has it. In all other cases, or with `--web`, it downloads
`GE-Proton11-19` from GitHub. It always takes this one version and checks it with SHA-512.

**Moko paints on the graphics card only with DXVK 3.2.1 or later.** DXVK is the part of Proton that runs Direct3D 11 on Linux. An
older DXVK refuses one call of Moko, `CreateDeviceContextState` with a newer device interface. Moko then paints with the
processor. That is slow, and Moko shows no message. DXVK repaired this on 2026-12-03 (commit `069a0ce15`).

| Proton | DXVK | Result |
|---|---|---|
| Proton Experimental of 2026-12-09, from Steam | 3.2.1 | Works. Painting, undo, files and the pen are tested |
| `GE-Proton11-19` of 2026-12-14, from GitHub | 3.2.1 | Works. Painting, undo, files, pen pressure, tilt and the eraser end are tested by hand with the real tablet. The numbers under "Results" are not measured again |
| `UMU-Proton-11.0-2e` of 2026-11-18, from GitHub | 2.7.1 | Moko starts, but it paints with the processor |
| `Proton 11.0-3` of 2026-11-24, the normal one in Steam | Older than the repair | Not tested. By its date, it has the same fault |

On a hidden test screen, the menu bar reacted the same with the first three: 0 of 80 entries were late after fast mouse
movements. The pen repair fits all three.

`PROTON_DIR=/path bash install.sh` takes another Proton. The script warns you when its DXVK is too old. `PROTON_DIR` and
`--web` work only while Moko has no Proton. [Repair](#repair) tells how to change the Proton later.

## Graphics cards and drivers

Moko paints through Direct3D 11. DXVK translates that to Vulkan, and the driver of the card does the rest. DXVK 3.2.1 asks each card
for Vulkan 1.3 and for some newer functions. `report.py` asks the card for the same functions, and `install.sh` warns when one is
missing. Then Moko paints with the processor.

| Card | Driver | Lowest version |
|---|---|---|
| NVIDIA | The one from NVIDIA | 575.51 |
| NVIDIA | NVK, the free one in Mesa | Mesa 25.1 |
| AMD | RADV in Mesa | Mesa 25.0 |
| Intel | ANV in Mesa | Mesa 25.1 |

New NVIDIA drivers do not support old cards. For the GTX 745 to 750 Ti, the GTX 900 and the GTX 10 cards, 580 is the last driver.
For the GTX 760 to 780 Ti it is 470, and that is too old for Moko. This is in the file `supported-gpus.json` of the NVIDIA driver
595.112.07. Nobody tested Moko with these cards.

Intel chips from before 2015 use another driver, `hasvk`. In the list of Mesa it does not have the function
`VK_KHR_load_store_op_none`. So DXVK refuses these chips, with any driver. Nobody tested this on such a chip.

The AMD drivers AMDVLK and AMDGPU-PRO are not on the list of DXVK. `report.py` shows `OTHER DRIVER` for them. Nobody tested them.

These versions are from the [DXVK project](https://github.com/doitsujin/dxvk/wiki/Driver-support), read on 2026-12-16. The next table
shows what each system ships, read from its package list on the same day.

| System | NVIDIA | Mesa |
|---|---|---|
| Ubuntu 26.04 | 595 and others | 26.2.4 |
| Ubuntu 24.04, Linux Mint 22 | 570 to 615. Take 580 or later | 25.2.8 |
| Debian 13 | **550.163, too old** | 25.0.7. Enough for AMD, too old for Intel. `trixie-backports` has 26.1.6 |
| Fedora 45 | Not in Fedora itself | 26.2.8 |
| Arch Linux | 620.85 | 26.3.2 |
| openSUSE Tumbleweed | Not looked up | 26.2.8 |

**AMD and Intel are not tested.** The start switches, the Wine settings and the pen repair do not depend on the card. These parts do:

- **The driver.** It is another program, with faults of its own. A picture can be wrong there and right on NVIDIA, or the other way
  round.
- **Waking up.** `gpu_awake.py` keeps only NVIDIA cards awake. If another card also wakes up slowly, each new stroke starts late.
- **Memory.** Graphics inside a processor have no memory of their own. Large pictures with many layers are slower there.
- **Two cards in one laptop.** DXVK takes the separate card before the one in the processor. `DXVK_FILTER_DEVICE_NAME` chooses another.
  Then also set `MOKO_GPU_AWAKE=no`, because `gpu_awake.py` keeps an NVIDIA card at full clocks even when Moko does not use it.

## Other Linux systems

The scripts use nothing that only Kubuntu has. `needs.py` looks for the libraries and programs that Moko needs. When one is
missing, it shows the command that installs the package.

Each system in this table was a small system without a desktop. It ran on the computer of the table "Tested on one computer",
with the kernel and the NVIDIA driver of that computer. The test used only the commands of the guide and the packages that
the script asked for. I added two libraries by hand, `libGL` and `libEGL`. A normal desktop has them already.

| System | glibc | Result with `GE-Proton11-19` |
|---|---|---|
| Ubuntu 26.04 | 2.43 | Installs, starts, uses the graphics card |
| Ubuntu 24.04, the base of Linux Mint 22 | 2.39 | Installs, starts, uses the graphics card |
| Debian 13 | 2.41 | Installs, starts, uses the graphics card |
| Fedora 45 | 2.44 | Installs, starts, uses the graphics card |
| Arch Linux, December 2026 | 2.44 | Installs, starts, uses the graphics card |
| openSUSE Tumbleweed, December 2026 | 2.44 | Installs, starts, uses the graphics card |
| Ubuntu 22.04 | 2.35 | Too old. The script says so and changes nothing |

Proton needs the C library glibc 2.38 or later. Moko needs about 8 s for its first start after the installation. Not tested on
these systems: the desktop, the pen, the sign-in and updates. Systems with a read-only base are not tested either, for
example Bazzite, SteamOS and Fedora Silverblue.

## What is installed, and where

Everything is in your home folder.

| Path | What it is |
|---|---|
| `~/.local/share/moko-wine/proton` | The private copy of Proton. A Steam update cannot change or remove it |
| `~/.local/share/moko-wine/compat` | The Windows folder of Moko: the program, your sign-in, brushes, settings |
| `~/.local/share/moko-wine/moko` | The launcher. It holds the start switches |
| `~/.local/share/moko-wine/gpu_awake.py` | Keeps an NVIDIA card awake while Moko is open |
| `~/.local/share/moko-wine/shortcut_args.py` | Writes the start switches into the Windows shortcut that an update uses |
| `~/.local/share/moko-wine/uninstall-moko` | Removes everything in this table |
| `~/.local/share/moko-wine/install.log` | The messages of the last installation or repair |
| `~/.local/share/moko-wine/start.log` | What Proton and Moko wrote at the last start. Read it when Moko does not start |
| `~/.local/share/moko-wine/my-settings.sh`, `my-settings.reg` | Only if you make them: your own settings |
| `~/.local/share/applications/moko.desktop` | The menu entry |
| `~/.local/share/mime/packages/moko.xml` | The file type `.moko` |
| `~/.local/share/icons/hicolor/*/apps/moko.png` | The icon of the app |
| `~/.local/share/icons/hicolor/*/mimetypes/application-x-moko.png` | The icon of `.moko` files |
| `~/.cache/protonfixes` | Only with GE-Proton: its small log. The uninstaller does not remove it |

Moko sees your real folders Documents, Pictures, Downloads, Music, Videos and Desktop, also when they have names in another
language. All other files are under the drive letter `Z:`. `AGENTS.md` shows how to give another disk its own drive letter.

A folder that does not exist on your computer stays a normal folder inside the Windows folder of Moko. A picture that you save
there is only there. `uninstall-moko` shows such files with the word `CAREFUL` before it asks you for a `yes`.

After the installation, Moko does not need Steam any more.

## Disk space

The installation needs up to 3.7 GB for a short time. After it, 2.7 GB stays in use. So `README.md` asks for 4 GB.

| What takes the space | Way A, `GE-Proton11-19` | Way B, `Proton Experimental` |
|---|---|---|
| Proton | 1.67 GB | 1.56 GB |
| Moko | 0.57 GB | 0.57 GB |
| A copy of the Moko setup file. The setup of Moko keeps it | 0.18 GB | 0.18 GB |
| The other files of the Windows folder | 0.32 GB | 0.34 GB |
| All of this, after the installation | 2.74 GB | 2.66 GB |
| The highest point, while the setup of Moko runs | 3.68 GB | 3.60 GB |

Measured on 2026-12-22 with Moko 1.0.0, in two test installations. 1 GB is 1,000,000,000 bytes here, so `du -h` shows a
smaller number. The highest point also counts the setup file in your Downloads folder, 0.18 GB. After the installation you can
delete that file.

- **Proton is more than half of it.** It holds all parts that a Windows program can ask for. Its .NET runtime and its browser
  engine alone are about 0.5 GB. The scripts remove nothing from Proton, because a smaller one is not tested.
- **The highest point comes from the setup of Moko.** It unpacks Moko into a temporary folder, 0.75 GB, and copies it from there
  to its place. Then it deletes the folder. An update runs this setup too, so keep 1 GB free.
- **Way B needs Proton two times:** one in Steam, 1.56 GB, and the private copy. On a btrfs disk the two share their blocks and
  take the space one time, until a Steam update changes the one in Steam.

## The five start switches

Moko is an Electron 43 app, so it has the engine of Chrome 150. It paints with WebGPU. The launcher `moko` adds these switches:

| Switch | Without it |
|---|---|
| `--in-process-gpu` | A separate program draws the window. Chrome then copies each picture with the processor, or a file needs more than 40 s to open |
| `--disable-legacy-window` | An invisible helper window lies over Moko. The last picture of a fast movement then stays away: buttons light up late or never |
| `--use-webgpu-adapter=d3d11` | Moko paints through Direct3D 12. A file that you open again shows an empty canvas, and undo leaves pieces of the stroke |
| `--enable-unsafe-webgpu` | Chrome does not accept Direct3D 11 for WebGPU |
| `--enable-dawn-features=d3d_skip_shader_optimizations` | The background work after a start takes about 100 s in place of 26 s to 34 s |

Direct3D 11 is as fast as Direct3D 12 in the brush test, and its picture is right. That the helper window holds back the
last picture is an explanation from the measurements. The effect of the switch itself is measured.

## Wine settings

The file `moko.reg` holds the registry settings. `install.sh` writes them.

| Setting | Reason |
|---|---|
| `powershell.exe` off | The setup asks PowerShell if Moko is open. The stand-in of Wine always says yes, so the setup stops |
| `wintab32` = `native,builtin` | Moko uses the small pen library of `pen_fix.py` |
| `dcomp` off, for `Moko.exe` | The DirectComposition of Wine is only a stub. Without it, Moko uses the normal way to a window |
| `Decorated` = `N`, for `Moko.exe` | Moko draws its own title bar. The title bar of KDE covered the menu of Moko |
| `MenuFont` = Arial | Moko writes its text in the Windows menu font. The default in Wine, Tahoma, has pixel letters in small sizes |
| `Colors`, `ThemeActive` = `0` | The thin frame around Moko and the Open and Save windows are dark, not white |

The launcher also sets these variables:

| Variable | Reason |
|---|---|
| `PROTON_USE_WOW64=1` | The setup is a 32-bit program. Without this variable its windows have no text |
| `SteamAppId=moko` | The window gets the name `steam_app_moko`, so the taskbar shows the icon of Moko |
| `WINEDLLOVERRIDES=winemenubuilder.exe=d` | Wine makes no menu entries of its own |
| `WINE_DISABLE_VULKAN_OPWR=1` | Only for a start without the switches: the picture is then not 4 pixels off |

## Your own settings

The launcher reads `~/.local/share/moko-wine/my-settings.sh` at each start. Write variables and start switches there.
`install.sh` writes `my-settings.reg` from the same folder after `moko.reg`. No repair changes these two files. `AGENTS.md` has a table
of wishes, for example bigger text or another graphics card.

| Test on 2026-12-16 | Result |
|---|---|
| `SWITCHES+=(--force-device-scale-factor=1.5)` | The window is larger, and the shortcut for updates has the switch too |
| `export DXVK_FILTER_DEVICE_NAME="RTX"` | Moko uses the card. With a name that fits no card, Moko does not start, without a message |
| `export MOKO_GPU_AWAKE=no` | The memory of the card falls to 405 MHz while Moko is open. Without this line it stays at 7501 MHz |
| `export DXVK_LOG_LEVEL=info DXVK_LOG_PATH=/tmp` | DXVK writes `/tmp/Moko_d3d11.log` and `/tmp/Moko_dxgi.log` |
| A line that is not bash | Moko starts as usual |
| `my-settings.reg` with another color | The color stays after a repair. Without the file, the next repair brings the normal color back |
| `Graphics mode`: `Safe`, in the Preferences of Moko | Moko starts and uses the card. Painting is not tested |

## Pen pressure: two faults in Wine

In Moko, set `Edit > Preferences > Pen tablet > Tablet input` to `WinTab (experimental)`. The default, `Windows Ink`, gets no
pen under Wine.

With WinTab alone, Moko got one pen event for a whole stroke and painted as with a mouse. There are two causes. Both are in
the public source of Wine, also in version 12.0-rc2 (read on 2026-12-15).

1. **Wine cancels its own pen events** (`dlls/winex11.drv/mouse.c`, `update_device_mapping`). When you change from the mouse to
   the pen, Wine opens the pen device, reads its buttons and closes it. For the X server, "close" also ends the pen events
   for Wine.
   *Repair:* `pen_fix.py` changes one name in the private copy of Wine: `XCloseDevice` becomes `XNoOp`, a function that does
   nothing. This costs less than 100 bytes of memory for each change between mouse and pen.
2. **Wine loses pen events for a window of another program** (`dlls/wintab32`, `AddPacketToContextQueue`). Moko reads the pen
   with a helper program. The events for the window of Moko find no reader there.
   *Repair:* a small library `wintab32.dll` in the Windows folder of Moko. It passes all calls on to the library of Wine. When
   a program asks for the pen of a foreign window, the library opens the pen a second time without a window, and that
   reader gets the events.

`pen_fix.py` writes the library byte by byte, with a comment for each instruction. So you do not need a Windows compiler, and
you do not have to trust a ready-made program file. When the Wine version looks different, the script changes nothing.

Result in the same test: 532 events in place of 1, with pressure and tilt. The eraser end erases. Mouse and pen in turns work.

**With a real tablet** (Wacom Intuos Pro M over Bluetooth, 2026-12-15), pressure, tilt and the eraser end work, and fast circles
look round. Over Bluetooth the tablet sends its reports in small groups. Moko then makes about 87 line points a second from
200 reports.

**To check your own pen,** read the log of Moko:
`~/.local/share/moko-wine/compat/pfx/drive_c/users/steamuser/AppData/Roaming/Mokobrush/logs/app.log`. Moko writes only the first
24 strokes after each start. Look for the lines with `tablet`. `packets=` is the number of pen reports in the stroke,
`pressure=` is the strongest pressure, and `eraser=1` is the eraser end.

## The NVIDIA card stays awake

Between two strokes, the card goes to its lowest clocks. The next stroke then starts slow, until the card is awake again. On the
RTX 3060, the first second of a stroke ran at 472 MHz, with the card 97 % busy. Awake, it runs at 1837 MHz and is 16 % busy.
`gpu_awake.py` asks the driver for "prefer maximum performance" while Moko is open. The driver ends this by itself when the
script ends, also after a crash.

- The cost: about 47 W in place of 22 W on the RTX 3060, while Moko is open.
- About 30 s after Moko closes, the script ends and the card can sleep again.
- On a computer without an NVIDIA card the script does nothing.

The same script also watches for two faults that Moko does not show:

| Message | Reason |
|---|---|
| `Moko runs without its Linux settings` | A Moko runs without the five start switches |
| `Moko cannot use your graphics card` | Moko found no graphics card that it can use, so it paints with the processor. Or it found only `llvmpipe`, which is not a graphics card but a program. Linux offers it when the card has no Vulkan driver. There is no message when you set `Graphics mode` to `Software` in Moko |

## Video memory

Moko needs about 1.5 GiB of video memory, the memory on the graphics card. When another program fills the card, strokes
freeze for a moment, and the line follows the cursor with a delay. A local AI model is one cause, because it can take most
of the card.

Measured on 2026-12-16 with the RTX 3060 (12 GiB), driver 595.112.07 and Moko 1.0.0:

| What | Value |
|---|---|
| Video memory of Moko | 1541 MiB |
| Video memory of the desktop and the other programs | About 1300 MiB |
| Video memory of a local AI model, llama.cpp in Unsloth Studio | 9434 MiB |
| Free video memory when the model closed | 207 MiB |
| Strokes that froze for 100 ms or more while the card was full, in Moko's log | 11, at most 750 ms |
| Strokes that froze after the model closed and Moko started again | 0 of 11. The longest pause was 26 ms |

- The clocks were not the cause. `gpu_awake.py` held the card at 1837 MHz.
- A test by hand: when the model closed, a small delay stayed until Moko started again.
- llama.cpp with `--fit` puts a model into the video memory that is free when the model loads. A model that loads before
  Moko leaves too little for Moko.

To repair the fault:

1. Unload or close the program that fills the card.
2. Close Moko.
3. Start Moko from the menu.

To prevent the fault, start Moko before you load an AI model. If the model must load first, leave 1.5 GiB more video
memory free.

To find the fault:

- `nvidia-smi` shows the video memory in use, and the video memory of each program.
- `journalctl -k -b | grep -c "Failed to allocate NVKMS"` counts the failed allocations of the NVIDIA driver since the
  computer started. A number above 0 means that the card was full at some time. Only members of the groups `adm`,
  `wheel` and `systemd-journal` can read these lines. For other users the count is always 0.
- Moko writes `gapfill` entries into `app.log`. `longest=` is the longest pause of a stroke, in ms. In a log of 50 starts
  (Moko 1.0.0, December 2026), no start has more than 24 entries. The first 8 entries of a start can have any pause. Each of
  the 190 entries after them has a pause of 9 ms or more.

## Updates

Moko looks for updates itself. The check works under Wine: in a test, `Moko is up to date` came 11 of 11 times. The log of 50
starts also has two checks that failed. Both lost the connection (`ECONNRESET`), on 2026-12-15.

Moko loads the new setup file in the background. After a click on `Restart Moko and update`, it starts the setup and closes.
The setup replaces the files and starts Moko again through its Windows Start-menu shortcut. The launcher writes the five
switches into that shortcut before every start, so the new Moko starts with them.

| Test, with the setup file of 1.0.0 in place of a new version | Result |
|---|---|
| Moko closes when the setup starts, as in a real update | The files are replaced after 9 s. Moko starts again with all five switches |
| Moko stays open | The setup waits 10 s and gives up. Nothing changes |

- In the first half minute after a start, Moko needs up to 21 s to close. An update in that time can fail. Start it later.
- A real update could not be tested: 1.0.0 was the only version on 2026-12-15.
- If an update fails, close Moko, download the new version from the website and run `~/.local/share/moko-wine/moko --install`.
  It takes the newest setup file in your Downloads folder. You can also give it a file: `moko --install FILE`. This takes
  about 6 s and keeps your sign-in, brushes and settings.

## Repair

Run `bash install.sh` without a setup file. It writes the launcher, the Wine settings, the pen repair and the menu entry again.
It also makes the links to your folders that are missing. It does not touch your sign-in, brushes or settings in Moko.

To get a fresh Proton, close Moko and move the folder `~/.local/share/moko-wine/proton` to the trash. Then run
`bash install.sh`, or `bash install.sh --web` for the one from GitHub. Your sign-in, brushes and settings stay. They are in the
folder `compat`.

When `install.sh` shows `Moko works, but the pen has no pressure`, the Wine in this Proton is newer than the pen repair. Take the
one from GitHub: the pen repair fits it.

**From a newer Proton to an older one**, for example from 12.0 to 11.0, run `bash install.sh` two times. Proton then makes its own
part of the Windows folder new: the registry and `wintab32.dll`, but no file of Moko. It does that after the pen repair of the
first run, so only the second run brings the pen back. `report.py` shows `Pen repair` as `there` after both runs, because it does
not look into `wintab32.dll`. Tested on 2026-12-22 with `GE-Proton11-19` and a Windows folder that was only marked as 12.0. The
test had no tablet: it looked at the files, and Moko started with the graphics card.

## Tests of the scripts

`python3 check.py` runs the checks of the first kind in some seconds, without Wine, a screen or a network. "Real Wine" is an
installation of the real Moko on a hidden screen, before each release. "Once" is a test of December 2026, with Moko 1.0.0.

| Case | Result | Checked by |
|---|---|---|
| Proton stops with an error while it makes the Windows folder | The script names the step. The next run completes the folder | `check.py` |
| `Ctrl+C` while Proton is copied | The script names the step. The same command again completes the installation | Real Wine |
| A Downloads folder with Cyrillic letters and spaces, an empty file of a download that still runs | The right setup file is found and installed | `check.py` |
| A Windows folder that already holds files | It stays as it is | `check.py` |
| A Steam update changes the files that Proton watches | Proton writes its libraries again. The pen repair stays | Real Wine |
| An update of Moko starts it without the start switches | One message: `Moko runs without its Linux settings` | Real Wine |
| A start without a driver for the graphics card | One message: `Moko cannot use your graphics card` | Real Wine |
| A repair with `my-settings.reg`, then without it | Its values are written, then the values of `moko.reg` again | Real Wine |
| No Steam on the computer | The script downloads Proton from GitHub, and Moko starts | Real Wine, in 6 other Linux systems |
| `Ctrl+C` in the middle of the download, one time with `curl` and one time with `wget` | The next run goes on at the same place | Once |
| A Proton that the pen repair does not know, then the one from GitHub | The script shows `Moko works, but the pen has no pressure`. With the one from GitHub that line is gone and the pen repair is there. The folder `Mokobrush` with the settings of Moko stays the same | Once |
| A damaged download | The script deletes it and says so. It installs no Proton | `check.py` |
| A Proton in Steam that is too old for Moko | The script says so and takes the one from GitHub | `check.py`, once |
| Uninstall with a foreign file in the Moko folder | Only the files of Moko go to the trash | `check.py` |
| Uninstall when the trash does not work | Nothing is lost. The script says what it did not move | `check.py` |

## What did not work

| Way | Why not |
|---|---|
| `UMU-Proton-11.0-2e` | Its DXVK is too old. Moko starts, but it paints with the processor |
| Wine 10.0 of Ubuntu | Moko showed no window. With DXVK added, it painted with the processor only |
| Direct3D 12 for the canvas | Wrong pictures after undo and after opening a file |
| `Windows Ink` as tablet input | No pen events under Wine |
| `moko --wine` for a repair after the drive links were cut | It does not set the links `C:` and `Z:`. A normal start and `install.sh` do |
| A pen library for `Moko.exe` only | A helper program reads the pen, so the rule must hold for all programs in the folder |
| `Noto Sans` as menu font | Clean text, but its bold letters do not arrive in Moko |
| A start of Moko without the five switches | A white window, or a slow one |
| The Moko setup with its windows | Its last window starts Moko without the five switches. So `moko --install` runs it without windows |

## Limits

This is not a project of Cubebrush, the maker of Moko. The scripts contain no file of Moko. They do not change Moko, its
sign-in or its license check.

One license covers one person on two computers. This installation counts as one of the two. The license agreement of Moko
(version 3, December 2026) names computers with Windows or Mac. It does not name Linux.

Cubebrush did not make these scripts. Do not send them a problem that you have only on Linux. Moko and the Moko logo are marks
of Cubebrush, LLC.
