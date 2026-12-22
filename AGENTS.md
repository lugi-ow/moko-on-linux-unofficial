# AGENTS.md: read this first if you are an AI

This repository installs Moko, a Windows painting app by Cubebrush, on Linux. It runs Moko through a private copy of Proton.
The repository holds scripts and pages, and no file of Moko. It is not a project of Cubebrush.

People will give you this repository for one of three jobs: install Moko, fit it to their computer, or find a fault. Each job
has a section here. Most of these people are artists. Use plain words, and ask before you change their system.

## Start here

```bash
python3 report.py
```

It shows the Linux system, the graphics card and its driver, the tablets, and the state of Moko. It changes nothing. Run it
before and after your work. If you cannot run commands, ask the user to run it and to paste the text. It shows no user name
and no home folder path, but it names the graphics card and the tablets.

Run all commands in the folder of this repository. Keep this folder on the computer, because a repair needs it. Its best place
is `~/Downloads/moko-on-linux`, because the commands of `README.md` use that path. For a new version of this repository:
`git pull` (or a new download of it), then `bash install.sh`. That keeps the sign-in, the brushes and the settings of the user.

## Map

`MAP.md` lists each file of this repository, its functions, and who calls whom. Look for a name there with `grep`, then open
only the file that its line names. `HOW-IT-WORKS.md` gives each setting with its reason, its number and its test.

On the computer of the user, all is in `~/.local/share/moko-wine`, called `M` here:

| Path | What it is |
|---|---|
| `M/proton` | The private Proton. You can replace it |
| `M/compat` | The Windows folder: Moko, the sign-in, brushes, settings. **Never delete it** |
| `M/my-settings.sh`, `M/my-settings.reg` | The wishes of the user. See "Fit it to the user" |
| `M/install.log` | The messages of the last installation |
| `M/start.log` | What Proton and Moko wrote at the last start |
| `M/compat/pfx/drive_c/users/steamuser/AppData/Roaming/Mokobrush/logs/app.log` | The log of Moko, one JSON object in each line |

## Install Moko for a user

Three things only the user can do: download Moko, use `sudo`, and sign in.

1. Run `python3 report.py`. If it shows `TOO OLD`, `OTHER DRIVER` or `NONE` at `Graphics card`, look into "Find a fault" first. Moko is very slow without the card.
2. Ask the user to download the Windows version from the Moko website into the Downloads folder. The website needs their account.
3. Tell the user that the installation accepts the license agreement of Moko. The agreement names computers with Windows or
   Mac, not Linux. Wait for a yes.
4. Run `bash install.sh`. It takes Proton from Steam (`Proton Experimental`), or it downloads 600 MB from GitHub. With `--web` it
   downloads also when Steam has one. When Moko has a Proton already, it keeps that one. It needs no root. Allow 15 minutes.
   For a setup file outside the Downloads folder, add its path:
   `bash install.sh /path/Moko-1.0.0-windows-x64-setup.exe`.
5. If it stops at missing packages, give the user the `sudo` command that it shows. Then run `bash install.sh` again. When it
   names packages and goes on, they are optional: without them, the menu icon or the messages of the scripts can be missing.
6. It worked when the last line starts with `Done.` Read the lines before it too: after `CAREFUL` or `the pen has no pressure`
   the script goes on. After a stop, run the same command again. It goes on where it was.
7. Ask the user to start Moko from the menu, to sign in, and to set `Edit` > `Preferences` > `Pen tablet` > `Tablet input` to
   `WinTab (experimental)`. Then they paint some light and some strong lines.
8. Run `python3 report.py` again. Good: `paints with nvidia` (or `amd`, `intel`), and pen lines with a high strongest pressure.

Moko updates itself: the user clicks `Restart Moko and update` in Moko. `bash install.sh` without a path runs a setup only when
Moko is missing. For a new setup file that the user downloaded, give its path. A real new version was not tested.

## Fit it to the user

Use the first place that can do it:

1. **The Preferences of Moko** (`Edit` > `Preferences`). They are the same as on Windows.
2. **`M/my-settings.sh`**, a bash file that you make. The launcher reads it at each start. Use `export NAME=value` for a variable
   and `SWITCHES+=(--name)` for a start switch of Moko.
3. **`M/my-settings.reg`**, a Wine registry file that you make. `install.sh` writes it after `moko.reg`. Run `bash install.sh` after a
   change of it.
4. **A change of these scripts.** Do this last, and tell the user: the next version of this repository does not know the change.

A repair and a new version of this repository do not change the two files of the user. Do not edit the installed `M/moko`, because
each repair writes it again.

| Wish | Do this | Tested |
|---|---|---|
| Bigger text and buttons | In Moko: `Interface size` | Not proven |
| Another look or language | In Moko: `Interface theme`, `Accent color`, `Display language` | No |
| Two graphics cards: choose one | `export DXVK_FILTER_DEVICE_NAME="RTX"`, with a part of the name in the report. Without it, the separate card comes first. With a name that fits no card, Moko does not start. For the card in the processor, also `export MOKO_GPU_AWAKE=no`: else the NVIDIA card stays at full clocks | Only with one card |
| Let the NVIDIA card sleep, for a laptop on battery | `export MOKO_GPU_AWAKE=no`. New strokes can then start late | Yes |
| Moko in another folder or on another disk | `MOKO_HOME="/path/moko" bash install.sh`, only for a new installation. The disk needs a Linux file system, not NTFS or exFAT. Later repairs find the folder through the menu entry. When the menu entry is lost, a repair without `MOKO_HOME` makes a second Moko, with a second sign-in and a second seat of the license: repair with `MOKO_HOME` again. Tell the user the new path, because `README.md` names only the normal one | Yes |
| A drive letter for another disk | `ln -s "/path" M/compat/pfx/dosdevices/e:`. Without it, all files are under `Z:` | Yes |
| Rules for the window, in a tiling desktop | The window class is `steam_app_moko` | Only on KDE |
| Other colors for the Open and Save windows | Copy the part `Colors` of `moko.reg` into `my-settings.reg` and change the numbers | Yes |
| Another Proton | Close Moko. Move `M/proton` to the trash. Then `PROTON_DIR="/path" bash install.sh`. It needs DXVK 3.2.1 or later. When it is older than the Proton before, run `bash install.sh` one more time, else the pen has no pressure | Yes. The older one without a tablet |
| Start without one of the five switches | Write the whole list in `my-settings.sh`: `SWITCHES=(--a --b)`. Keep `--use-webgpu-adapter=d3d11` and `--enable-unsafe-webgpu`: without them undo and opened files go wrong, and a warning comes at each start. The reasons are in `HOW-IT-WORKS.md` | Only `SWITCHES+=` |
| Brushes and settings from another computer | In Moko: `Export / Import workspace`. Do not copy the folder `Mokobrush`, because it holds the sign-in | No |
| A tablet from another maker | Linux must see it as a tablet: the report shows it at `Tablets` | No |

After each change: close Moko, start it from the menu, and run `python3 report.py`. Tell the user how to undo the change:

- In `my-settings.sh`: remove the line.
- In `my-settings.reg`: Wine keeps a value after its line is gone. Write `"Name"=-` under its key to remove a value, or `[-KEY]` to
  remove a key. Then run `bash install.sh`. When `moko.reg` sets the same value, remove the line instead and run `bash install.sh`:
  it writes the value of `moko.reg` again.

## Find a fault

| Sign | Reason | Do this |
|---|---|---|
| `DRIVER TOO OLD`, or `NONE` at `Graphics card` | Moko needs NVIDIA 575.51, Mesa 25.0 (AMD), or Mesa 25.1 (Intel, and NVK: the free driver for NVIDIA cards) | Update the driver. "Graphics cards and drivers" in `HOW-IT-WORKS.md` lists what each system ships, and the last driver for old NVIDIA cards |
| `CARD TOO OLD` | The card lacks a function that DXVK needs, for example Intel chips from before 2015 | No driver helps. Moko paints with the processor, and that is slow |
| `OTHER DRIVER` | An AMD card with an AMD driver, AMDVLK or AMDGPU-PRO. DXVK supports only RADV in Mesa | Remove the AMD driver, so that Mesa drives the card. Nobody tested it |
| `Proton` says `TOO OLD` | DXVK older than 3.2.1. Moko paints with the processor | Close Moko. Move `M/proton` to the trash. Run `bash install.sh --web` |
| `Graphics mode` says `Software` | Somebody chose it in Moko | `Edit` > `Preferences` > `Graphics compatibility` > `Graphics mode`: `Normal` |
| `paints with the processor`, but all the rows before are good | Unknown. DXVK can tell it | Write `export DXVK_LOG_LEVEL=info DXVK_LOG_PATH=/tmp` into `my-settings.sh`, start Moko, read `/tmp/Moko_d3d11.log` |
| Dots, streaks or wrong pieces in the picture | Often the graphics driver | In Moko: `Graphics mode`: `Safe`. Then a newer driver |
| Moko says that it paints with the built-in graphics | A laptop with two cards. Its advice is for Windows | `DXVK_FILTER_DEVICE_NAME`, see "Fit it to the user" |
| Each new stroke starts late, then the brush is fast | The card sleeps between the strokes. `gpu_awake.py` wakes only NVIDIA cards | AMD has a switch in `/sys/class/drm/card*/device/power_dpm_force_performance_level`. It needs root, and nobody tested it with Moko |
| Strokes freeze for a moment, also with the card at full clocks | Another program fills the video memory, for example a local AI model. Moko needs about 1.5 GiB | Run `nvidia-smi`. Unload or close the other program. Close Moko. Start it from the menu. "Video memory" in `HOW-IT-WORKS.md` has the checks |
| Buttons light up late, undo leaves pieces, an opened picture is empty | `open WITHOUT its start switches` | Close Moko. Start it from the menu |
| Pen lines without pressure | `Pen repair` says `MISSING`, or Moko uses `Windows Ink` | Run `bash install.sh`. Set `Tablet input` to `WinTab (experimental)`. If `Pen repair` still says `MISSING`, the Proton is newer than the repair: close Moko, move `M/proton` to the trash, run `bash install.sh --web` two times. "Repair" in `HOW-IT-WORKS.md` has the reason |
| No pen at all | `Tablets` says `none now` | Solve it in Linux first, without Moko |
| Moko does not start | Read `M/start.log`, then `M/install.log` | Run `bash install.sh`. It writes the scripts, the settings and the menu entry again and keeps the sign-in. When it cannot repair a part, one of its lines says what to do |

- In `app.log`, the WebGPU state `ready` does not prove a graphics card. Search for `vendor`: its value must be `nvidia`, `amd`
  or `intel`. An empty vendor is `llvmpipe`, a program. The quotes in these lines have backslashes (`\"vendor\":\"nvidia\"`),
  because `detail` holds JSON as text. `report.py` shows the result at `Last start`.
- In `start.log`, `Error while copying to ".../nvngx_update.exe": No such file or directory` is not a fault. Proton copies three
  optional files of the NVIDIA driver, and some NVIDIA drivers have only two of them, 595 among them. The line names the
  target, not the missing file. A Moko that paints with the NVIDIA card writes this line too.
- The first start after an installation needs about 8 seconds.
- Moko logs only the first 24 lines that the user paints after each start.
- `gapfill` entries in `app.log` follow another rule. "Video memory" in `HOW-IT-WORKS.md` gives it.

## Never do this

- Do not delete, rebuild or share `M/compat`. The folder `Mokobrush` in it holds the sign-in and one of the two places of the license.
- Do not run `uninstall-moko` before the user says so. First they remove the computer from the device list of their Moko account.
  Never add `--yes` in the real installation, because then it asks nothing.
- Do not change files of Moko, its sign-in or its license check. Do not add a file of Moko to this repository.
- Do not unpack or read the code of Moko, for example `app.asar`. Its license agreement forbids it. Use its log.
- Do not start `Moko.exe` yourself with Wine or Proton. Use `M/moko`: it adds the start switches.
- Do not start the real Moko from your own shell. Ask the user to start it from the menu. `M/moko` runs until 30 s after Moko
  closes. A shell with a time limit can end it, and Moko with it, and then a picture that is not saved is lost.
- Do not force the Moko of the user to end. The user can have a picture that is not saved. Ask them to close it.
- Do not use `sudo` for these scripts. Only the packages of `needs.py` and a graphics driver need it.
- Do not use winetricks or the Wine of the system in `M/compat`.

## Change this repository

Keep the README free of technical facts. Put them into `HOW-IT-WORKS.md`, with the test or with the words "not tested". Use short,
plain sentences in all pages and messages.

The table "Shared facts" in `MAP.md` names each fact that two files use, its home, and the files that read it. Change them
together. Keep `MAP.md` true when you add, move or rename a file or a function: `python3 check.py` fails when it is not.

Check your change with an installation of its own. It does not touch the real one:

```bash
python3 check.py
(   # in a subshell: a later repair in this terminal must not go to the test folder
  export MOKO_HOME=~/.cache/moko-test/home MOKO_SHARE=~/.cache/moko-test/share
  bash install.sh ~/Downloads/Moko-*-windows-x64-setup.exe
  "$MOKO_HOME/moko" &
  # Wait until the report says who paints: some seconds, on a busy computer much longer
  timeout 120 bash -c 'until python3 report.py | grep "paints with" | grep -qv "nothing yet"; do sleep 3; done'
  python3 report.py
  "$MOKO_HOME/moko" --wine taskkill /IM Moko.exe
  timeout 60 bash -c 'while "$MOKO_HOME/moko" --is-open; do sleep 1; done'     # Moko needs up to 21 s to close
  "$MOKO_HOME/uninstall-moko" --yes
)
```

Do not sign in to the test installation, because that takes a license place. Without a sign-in Moko makes no new document. So only
the user can test painting, in the real installation.

Not tested by anybody yet: AMD and Intel cards, laptops with two cards, more than one screen, the desktops of other Linux systems, a
real update of Moko. If you and your user tested one of these, tell it in an issue, with the text of `report.py`.
