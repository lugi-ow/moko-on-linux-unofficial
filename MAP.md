# MAP.md: each file, its functions, and who calls whom

Look for a name here, then open only the file that its line names. `python3 check.py` keeps this page true. Each file of this
folder has its heading, each function and each start switch has its line, and each line names something that exists. `M` is the
Moko folder on the computer of the user, normally `~/.local/share/moko-wine`.

## Who calls whom

**Install or repair**, `bash install.sh`:

1. `install.sh` runs `needs.py`, then `report.py --card`.
2. It looks for the Proton Experimental of Steam. `too_old()` asks `report.py --proton` about its DXVK.
3. When Moko is missing, `moko --setup-file` finds the setup file in the Downloads folder.
4. It copies `moko`, `uninstall-moko`, `gpu_awake.py` and `shortcut_args.py` into `M`.
5. It copies Proton from Steam into `M/proton`, or `download()` gets GE-Proton from GitHub.
6. `windows()` makes the Windows folder `M/compat`. `pen_fix.py` repairs the pen in the copy of Proton.
7. `windows()` runs `regedit` with `moko.reg`, then with `M/my-settings.reg`.
8. `moko --is-open`, then `moko --install SETUP_FILE` runs the setup of Moko.
9. `link()` links the Windows folders of the user to the real folders.
10. `exe_icon.py` writes the icons. `moko.desktop` and `moko-mime.xml` go into the menu.

**Start**, from the menu entry or with a double-click on a `.moko` file:

1. `moko` sets the variables for Proton and reads `M/my-settings.sh`.
2. `shortcut_args.py` writes the start switches into `Moko.lnk`.
3. `gpu_awake.py` starts Proton with `Moko.exe` and the start switches. It watches Moko until Moko closes.

**Uninstall**, `bash M/uninstall-moko`: `moko --is-open`, the question, then `trash()` for each part.

**Report**, `python3 report.py`: `needs.py`, `cards()`, `pens()`, the Proton of `M`, `moko_windows()` and `last_start()`.

## Shared facts

Change a fact in its home, then in each file that reads it.

| Fact | Its home | Read by |
|---|---|---|
| The lowest DXVK, 3.2.1 | `DXVK` in `report.py` | `install.sh` through `report.py --proton`, `HOW-IT-WORKS.md`, `AGENTS.md` |
| The lowest drivers, the functions of a card | `NEED`, `DRIVER` and `FUNCTIONS` in `report.py` | `HOW-IT-WORKS.md` "Graphics cards and drivers", `AGENTS.md` "Find a fault", `README.md` |
| The start switches | `SWITCHES` in `moko` | `HOW-IT-WORKS.md` "The five start switches". `SWITCH` in `gpu_awake.py` holds the one that shows a right start, and `report.py` imports it |
| A Moko of this folder runs | `moko_is_open()` in `moko` and `moko_windows()` in `gpu_awake.py`: one question in two languages. Only the one in `moko` counts the helper programs of Moko too | `install.sh` and `uninstall-moko` through `moko --is-open`. `report.py` imports `moko_windows()` |
| What the log of Moko says | `last_start()` in `gpu_awake.py` | `report.py` imports it |
| The marks of the pen repair | `NEW` and `REAL` in `pen_fix.py` | `report.py` imports them |
| The files in `M` | `install.sh` writes them | `MINE` in `uninstall-moko`, `HOW-IT-WORKS.md` "What is installed, and where", `AGENTS.md` "Map" |
| The Proton from GitHub | `WEB`, `WEB_SHA512` and `TESTED` in `install.sh` | `README.md`, `HOW-IT-WORKS.md` |
| The disk space | `HOW-IT-WORKS.md` "Disk space" | `README.md` "You need" and "Way B". The messages of `install.sh` name the 1.5 GB of Proton and the 600 MB of the download |
| The Linux packages | `PARTS` in `needs.py` | `INSTALL` in `needs.py`: one column for each package manager |
| The folder `M` | `install.sh`: `MOKO_HOME`, else the folder of the menu entry, else `~/.local/share/moko-wine` | `moko_folder()` in `report.py` looks in the same order |
| The Steam folders | `install.sh` and `moko`: one list in two copies | `check.py` compares them |
| The messages on the screen | The scripts | `README.md` "If something is wrong", `HOW-IT-WORKS.md`, `AGENTS.md` "Find a fault" |

## Pages

- `README.md`: for the artist. Three ways to install (commands, Steam, an AI), the pen, updates, repair, uninstall, the
  messages, the lowest drivers. No other technical facts.
- `HOW-IT-WORKS.md`: each setting with its reason, its number and its test. Read its section before you change a setting.
- `AGENTS.md`: for an AI that installs Moko for a user, fits it to the user, or finds a fault.

## `install.sh`

Installs or repairs Moko: `bash install.sh [--web] [SETUP_FILE]`. You can run it again at any time. It needs no root.
`MOKO_HOME`, `MOKO_SHARE` and `PROTON_DIR` change its folders.

- `--web`: take GE-Proton from GitHub, also when Steam has Proton Experimental. Only for a new copy of Proton
- `win_path()`: a Linux path as a Windows path on the drive `Z:`. Used for `regedit`
- `say()`: one line on the screen
- `stop()`: the reason on the screen, then exit 1
- `too_old()`: asks `report.py --proton` whether the DXVK of a Proton folder is too old
- `download()`: gets GE-Proton from GitHub into `M/proton.part`. It goes on after a stop, and checks the SHA-512
- `windows()`: runs a Windows program in `M/compat` through Proton. The output goes into `M/install.log`
- `link()`: links a Windows folder of the user, for example `Documents`, to the real folder. A folder with files stays

## `moko`

The launcher: `moko [FILE...]`. `install.sh` copies it into `M`. It holds the start switches and the variables for Proton.

- `--setup-file`: the newest Moko setup file in the Downloads folder. Called by `install.sh`
- `--is-open`: exit 0 when a Moko of this folder runs. Called by `install.sh` and `uninstall-moko`
- `--install`: `moko --install [SETUP_FILE]` runs the setup of Moko without its windows. Called by `install.sh`
- `--wine`: `moko --wine COMMAND...` runs a Windows command in `M/compat`. For people and agents
- `moko_is_open()`: a `Moko.exe` runs with the `STEAM_COMPAT_DATA_PATH` of this folder
- `newest_setup()`: the newest Moko setup file in the Downloads folder that is not empty
- `win_path()`: a Linux path as a Windows path on the drive `Z:`. The same as in `install.sh`

## `uninstall-moko`

Moves Moko and all that `install.sh` made to the trash. `install.sh` copies it into `M`. `MINE` lists the names in `M`.

- `--yes`: no question. For tests
- `trash()`: moves one file or folder to the trash, with `gio trash`

## `needs.py`

Shows the command that installs the missing Linux packages. Exit 1: Moko cannot run on this Linux. Called by `install.sh` and
`report.py`. `PARTS` lists each part with its package for apt, dnf, pacman and zypper.

- `is_there(part)`: a library, a command or the Python module `PIL` is there

## `report.py`

The report for a person or an AI that helps: `python3 report.py`. It changes nothing.

- `--card`: only the warning when Moko can use no graphics card. Called by `install.sh`
- `--proton`: `report.py --proton DIR` prints `new`, `old` or `unknown` for the DXVK of a Proton folder. Called by `install.sh`
- `read(path)`: the text of a file, or an empty text
- `moko_folder()`: the folder `M`, found in the same order as `install.sh` finds it
- `dots(version)`: `(25, 0)` as `25.0`
- `driver_of(vendor, driver)`: the maker and the driver version, from the numbers of a Vulkan driver
- `cards()`: the graphics cards that have a Vulkan driver, through `libvulkan`
- `fault(card)`: why Moko cannot use a card, or an empty text
- `card_warning(found)`: the warning when Moko can use no card
- `dxvk_of(proton)`: the DXVK version of a Proton folder
- `proton_verdict(proton)`: `new`, `old` or `unknown`
- `pens()`: the tablets that Linux sees now
- `graphics_mode()`: the `Graphics mode` that the user chose in Moko
- `row(name, text)`: one row of the report, with `~` for the home folder
- `main()`: the report, or the answer to `--card` or `--proton`

## `gpu_awake.py`

`gpu_awake.py COMMAND [ARGS...]` starts Moko, keeps an NVIDIA card at full clocks while Moko is open, and shows two warnings on
the desktop. Called by `moko`. `install.sh` copies it into `M`. With `MOKO_GPU_AWAKE=no` it leaves the card alone.

- `Modes`: the clock modes, in the form that the NVIDIA library asks for
- `open_card()`: a function that asks the NVIDIA driver for full clocks. Without an NVIDIA card it does nothing
- `moko_windows(folder)`: the command lines of the `Moko.exe` of a Moko folder. `report.py` imports it
- `log_end()`: where the log of Moko ends now
- `new_log_lines(at)`: the complete lines that Moko wrote into its log since `at`
- `painter(state, maker)`: who paints, from the WebGPU state of a start
- `last_start(lines)`: version, time, painter, pen lines and errors of the last start in the log. `report.py` imports it
- `card_lost(card)`: Moko paints with the processor, and the user did not choose that
- `tell(title, text)`: a message on the desktop, through `notify-send`
- `main()`: starts the command. Then each 3 seconds it wakes the card, looks for a Moko without its switches, and reads the log

## `shortcut_args.py`

`shortcut_args.py FILE.lnk [ARGS]` shows or sets the arguments of a Windows shortcut. Called by `moko` before each start, for
`Moko.lnk`: an update of Moko starts Moko through that shortcut. `install.sh` copies it into `M`.

## `pen_fix.py`

`pen_fix.py PROTON_FOLDER SYSTEM32_FOLDER` works around two pen faults of Wine, in the private copy of Proton only. Called by
`install.sh`. The faults: `HOW-IT-WORKS.md`, "Pen pressure: two faults in Wine".

- `keep_pen_events(driver)`: in `winex11.so`, `XCloseDevice` becomes `XNoOp`. Then Wine does not end its own pen events
- `exports(dll)`: the functions that a 64-bit Windows library offers
- `open_code(at, process_of, this_process, real)`: the machine code of one new `WTOpen` function
- `library(original)`: a new `wintab32.dll`, made from the one of Wine
- `pen_for_other_windows(source, folder)`: writes the `wintab32.dll` of Wine as `wintab32_wine.dll`, and the new one beside it
- `main()`: both repairs, then one line with the state

## `exe_icon.py`

`exe_icon.py SOURCE ICON_ROOT NAME` puts the icon of a Windows `.exe` or `.ico` into an icon folder. Called by `install.sh`. It
needs the Python module `PIL`.

- `ico_from_exe(data)`: an `.ico` from the first icon group of a Windows program

## `moko.reg`

The Wine settings: the pen library, the title bar, the font and the colors. `install.sh` writes them with `regedit`.

## `moko.desktop`

The menu entry. `install.sh` writes the path of `moko` in place of `@MOKO@`.

## `moko-mime.xml`

The file type `.moko`, so that a double-click on a picture opens Moko.

## `check.py`

`python3 check.py` runs the checks of this repository. No Wine, no screen, no network. Exit 1 when a check fails. Each
check runs with `HOME` and `MOKO_SHARE` in a temporary folder, so no check can change the files of the user.

- `text(name)`: the text of a file of this folder
- `data(path)`: the bytes of a file
- `write(path, content)`: writes a file, and makes its folder first
- `run(args, stdin, **env)`: runs a program with more variables, for at most 120 s
- `scratch()`: a new empty folder in the temporary folder
- `differences(cases)`: the cases whose result is not the expected one, as one line of text
- `constant(name, variable)`: a constant of a Python file, read without running the file
- `array(name, variable)`: the words of a bash array, without its comments
- `sources()`: the files of this folder that are not pages
- `is_code(name)`: a Python or bash file
- `check_syntax(name)`: the file parses: Python without a byte-code file, bash with `bash -n`
- `check_header(name)`: the comment at the top of a code file is at most 2 lines of 100 letters
- `parsed(name)`: what this page must list for a file: its functions, its classes and the start switches that it reads
- `mapped()`: the names at the start of the lines of this page, for each file
- `check_map(name)`: this page has the heading of the file, a line for each name, and no line for a name that is gone
- `check_headings(_)`: each heading of this page names a file that is there
- `check_facts(_)`: each name in the table "Shared facts" is in the file that the table names
- `check_copies(_)`: a fact with two homes is the same in both: numbers, switches, Steam folders, `PARTS`
- `check_readme(_)`: each message that `README.md` quotes is in a script. `SKIP` where there is no `README.md`
- `anchors(page)`: the anchors that GitHub makes for the headings of a page
- `check_links(_)`: each link of a page goes to a file with the same capitals, and to a heading that is there
- `check_report(_)`: the verdicts of `report.py` at the limits in `NEED` and `DXVK`, and one AMDVLK case traced by hand
- `check_log(_)`: `gpu_awake.py` warns only when Moko paints with the processor, and the user did not choose that
- `check_pen_events(_)`: `keep_pen_events()` changes the file once, and never the file of Steam behind a link
- `check_pen_library(_)`: the new `wintab32.dll` has the functions of the one of Wine. `SKIP` without objdump or Proton
- `check_lnk(_)`: `shortcut_args.py` sets the arguments of a made-up shortcut and reads them back
- `made_up_moko()`: a Moko folder with links to folders of the user, and a `gio` that moves to a folder
- `check_uninstall(_)`: `uninstall-moko` moves only the files of Moko, and never a file behind a link
- `check_open(_)`: a Moko counts as open only for its own Moko folder
- `check_install(_)`: `install.sh` and `moko`, with a stand-in Proton in a made-up Steam
- `main()`: runs all checks, prints `[OK]`, `[FAIL]` or `[SKIP]` for each, then `PASSED n/total`
