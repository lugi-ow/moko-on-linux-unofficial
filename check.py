#!/usr/bin/env python3
"""check.py: checks of facts that a change can break without a sign. No Wine, screen or network.
Exit 1 when a check fails. MAP.md lists the functions of this file."""
import ast
import glob
import itertools
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
PAGES = ("LICENSE",)                                # and each .md file
FENCE = re.compile(r"^ *```.*?^ *```", re.S | re.M)  # a block of code in a page
EXE = "C:\\users\\steamuser\\AppData\\Local\\Programs\\Moko\\Moko.exe"
WINTABS = [path for folder in ("~/.local/share/moko-wine/proton", "~/.*/*/steamapps/common/Proton*")
           for path in glob.glob(os.path.expanduser(folder + "/files/lib/wine/x86_64-windows/wintab32.dll"))]
ROOT = tempfile.mkdtemp(prefix="moko-check-")
for name in ("MOKO_HOME", "PROTON_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
    os.environ.pop(name, None)
os.environ.update(HOME=ROOT + "/home", MOKO_SHARE=ROOT + "/share", PYTHONDONTWRITEBYTECODE="1")   # never the user's files
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)


def text(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def data(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, content):
    """Write a file, and make its folder first."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb" if isinstance(content, bytes) else "w") as f:
        f.write(content)


def run(args, stdin="", **env):
    """Run a program with more variables, for at most 120 s."""
    return subprocess.run(args, input=stdin, capture_output=True, text=True, env=dict(os.environ, **env), timeout=120)


def scratch():
    return tempfile.mkdtemp(dir=ROOT)


def differences(cases):
    """The cases whose result is not the expected one, from {label: (result, expected)}."""
    return "; ".join(f"{label}: {got!r}, not {want!r}" for label, (got, want) in cases.items() if got != want)


def constant(name, variable):
    """A constant of a Python file of this folder, read without running the file."""
    for node in ast.parse(text(name)).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == variable for t in node.targets):
            return ast.literal_eval(node.value)


def array(name, variable):
    """The words of the bash array VARIABLE=(...) in a file of this folder, without its comments."""
    body = re.search(rf"^{variable}=\((.*?)\)\s*(?:#.*)?$", text(name), re.M | re.S)[1]
    return [word for line in body.splitlines() for word in line.split("#")[0].split()]


def sources():
    """The files of this folder that are not pages."""
    return sorted(n for n in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, n)) and not n.startswith(".")
                  and not n.endswith(".md") and n not in PAGES)


def is_code(name):
    return name.endswith(".py") or text(name).startswith("#!/usr/bin/env bash")


def check_syntax(name):
    """The file parses: Python without a byte-code file, bash with bash -n."""
    if name.endswith(".py"):
        ast.parse(text(name), name)
        return ""
    return subprocess.run(["bash", "-n", os.path.join(HERE, name)], capture_output=True, text=True).stderr.strip()


def check_header(name):
    """The comment at the top of a code file, # lines and a Python docstring, is at most 2 lines of 100 letters."""
    lines = text(name).splitlines()
    top = list(itertools.takewhile(lambda line: line.startswith("#"), lines[1:] if lines[0].startswith("#!") else lines))
    first = ast.parse(text(name)).body[:1] if name.endswith(".py") else []
    if first and isinstance(first[0], ast.Expr) and isinstance(first[0].value, ast.Constant):
        top += lines[first[0].lineno - 1:first[0].end_lineno]
    units = sum(max(1, -(-len(line) // 100)) for line in top)
    return units > 2 and f"{units} lines of 100 letters at the top, not 2"


def parsed(name):
    """What MAP.md must list for a file: its functions, its classes and the start switches that it reads."""
    code = text(name)
    if name.endswith(".py"):
        tree = ast.parse(code)
        found = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        for node in ast.walk(tree):                 # "--card" in sys.argv, sys.argv[1:2] == ["--proton"]
            if isinstance(node, ast.Compare) and "sys.argv" in ast.unparse(node):
                found |= {c.value for c in ast.walk(node) if isinstance(c, ast.Constant) and str(c.value).startswith("--")}
        return found
    if code.startswith("#!/usr/bin/env bash"):
        return (set(re.findall(r"^([A-Za-z_]\w*)\(\) *\{", code, re.M))        # functions at the start of a line
                | set(re.findall(r"^\s+(--[\w-]+)\)", code, re.M))              # switches of a case
                | set(re.findall(r'!?= "?(--[\w-]+)"? \]', code)))             # switches of a test: [ "$a" = --web ]
    return set()


def mapped():
    """The names at the start of the lines of MAP.md, for each file heading."""
    found, current = {}, None
    for line in text("MAP.md").splitlines():
        heading, item = re.match(r"## `([^`]+)`$", line), re.match(r"- `(--[\w-]+|\w+)", line)
        if heading:
            current = found.setdefault(heading[1], set())
        elif line.startswith("#"):
            current = None
        elif item and current is not None:
            current.add(item[1])
    return found


def check_map(name):
    """MAP.md has the heading of the file, a line for each name, and no line for a name that is gone."""
    listed = mapped()
    if name not in listed:
        return f"MAP.md has no heading ## `{name}`"
    missing, gone = parsed(name) - listed[name], listed[name] - parsed(name)
    return " ".join(filter(None, [missing and f"MAP.md needs a line for {sorted(missing)}.",
                                  gone and f"MAP.md lists {sorted(gone)}, which {name} does not have."]))


def check_headings(_):
    """Each heading of MAP.md names a file that is there."""
    gone = [name for name in mapped() if name not in sources()]
    return gone and f"MAP.md has headings for files that are not there: {gone}"


def check_facts(_):
    """Each name in the table "Shared facts" of MAP.md is in the file that the table names."""
    table = text("MAP.md").split("## Shared facts")[1].split("\n## ")[0]
    wrong = []
    for names, name in re.findall(r"((?:`[^`]+`(?:, | and )?)+) in `([^`]+)`", table):
        for fact in re.findall(r"`([^`]+)`", names):
            fact = fact.removesuffix("()")
            if name not in sources() or not re.search(r"(?<![\w-])" + re.escape(fact) + r"(?![\w-])", text(name)):
                wrong.append(f"{fact} in {name}")
    return wrong and f"not found: {wrong}"


def check_copies(_):
    """Facts with two homes agree: the numbers of report.py and the switches of moko in HOW-IT-WORKS.md, the DXVK number
    in AGENTS.md, SWITCH of gpu_awake.py, WEB in TESTED, the Steam folders of install.sh and moko, and PARTS of needs.py:
    2 blocks, and a package for each package manager in each row."""
    how, dots = text("HOW-IT-WORKS.md"), lambda version: ".".join(map(str, version))
    numbers = [dots(constant("report.py", "DXVK"))] + [dots(v) for v in constant("report.py", "NEED").values()]
    table = re.search(r"^## The \w+ start switches\n(.*?)\n## ", how, re.M | re.S)[1]
    switches = array("moko", "SWITCHES")
    web, tested = (re.search(rf'^{v}="([^"]*)"', text("install.sh"), re.M)[1] for v in ("WEB", "TESTED"))
    steam = [re.findall(r'"\$HOME/([^"]+)"', re.search(r"for s in (.*?); do", text(n), re.S)[1]) for n in ("install.sh", "moko")]
    blocks = [block.splitlines() for block in constant("needs.py", "PARTS").strip("\n").split("\n\n")]
    width = len(constant("needs.py", "INSTALL")) + 1
    return differences({
        "numbers that HOW-IT-WORKS.md does not give": ([n for n in numbers if not re.search(rf"(?<![\d.]){re.escape(n)}(?!\d)", how)], []),
        "the DXVK number in AGENTS.md": (numbers[0] in text("AGENTS.md"), True),
        "the switches in HOW-IT-WORKS.md": (sorted(re.findall(r"^\| `(--[^`]+)`", table, re.M)), sorted(switches)),
        "SWITCH of gpu_awake.py": (any(s.startswith(constant("gpu_awake.py", "SWITCH").decode()) for s in switches), True),
        "WEB in TESTED of install.sh": (web in tested, True),
        "the Steam folders of install.sh and moko": ((len(steam[0]) > 0, steam[1]), (True, steam[0])),
        "PARTS": ((len(blocks), [row.split()[0] for block in blocks for row in block if len(row.split()) != width]), (2, []))})


def check_readme(_):
    """Each message that README.md quotes in "If something is wrong" is in a script. SKIP where there is no README.md."""
    if not os.path.exists(os.path.join(HERE, "README.md")):
        return "SKIP: README.md is not in this folder"
    rows = text("README.md").split("\n## If something is wrong")[1].split("\n## ")[0].splitlines()
    quotes = [q for row in rows if row.startswith("| ") for q in re.findall(r"`([^`]+)`", row.split("|")[1])
              if len(q.split()) > 2]
    code = "".join(text(n) for n in sources())
    return differences({"quotes found": (len(quotes) > 0, True), "quotes that no script has": ([q for q in quotes if q not in code], [])})


def anchors(page):
    """The anchors that GitHub makes for the headings of a page: lower case, no punctuation but - and _, - for a space.
    The second heading with the same words gets -1."""
    slugs = [re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
             for heading in re.findall(r"^#{1,6} (.+)", FENCE.sub("", text(page)), re.M)]
    return [slug + (f"-{slugs[:i].count(slug)}" if slug in slugs[:i] else "") for i, slug in enumerate(slugs)]


def check_links(_):
    """Each link of a page goes to a file of this folder, with the same capitals, and to a heading that is there. Else
    GitHub shows no image or a dead link: after a heading changed, or for Pen.PNG when the file is pen.png."""
    links, broken = 0, []
    for page in sorted(n for n in os.listdir(HERE) if n.endswith(".md")):
        for link in re.findall(r'\]\(([^)]*)\)|<img [^>]*?src="([^"]*)"', FENCE.sub("", text(page))):
            path, _, anchor = re.sub(r'\s+"[^"]*"$', "", "".join(link)).partition("#")   # without a "title"
            if re.match(r"\w+:", path):                              # a web address: no network here
                continue
            path = re.sub(r"^\.?/", "", path)                        # ./x and /x start at the top of the repository
            links, folder, there = links + 1, HERE, " " not in path  # GitHub shows a path with a space as text
            for part in urllib.parse.unquote(path).split("/") if path else []:
                there = there and os.path.isdir(folder) and part in os.listdir(folder)  # same capitals, also on NTFS
                folder = os.path.join(folder, part)
            target = urllib.parse.unquote(path) or page
            if not there or (anchor and target.endswith(".md") and anchor not in anchors(target)):
                broken.append(f"{page}: {''.join(link)}")
    return differences({"links found": (links > 0, True), "links that GitHub cannot follow": (broken, [])})


def check_report(_):
    """report.py: the verdicts on made-up cards and Proton folders, at the limits in NEED and DXVK. A case traced by hand:
    AMDVLK 2.0.302 is (2 << 22) | 302 on vendor 0x1002, so the maker is AMDVLK, and the verdict is OTHER DRIVER."""
    import report

    def fault(maker, version, vulkan=(1, 4), missing=()):
        return report.fault(("card", maker, version, vulkan, set(missing)))
    cases = {"AMDVLK 2.0.302": (fault(*report.driver_of(0x1002, (2 << 22) | 302)),
                                "OTHER DRIVER, DXVK supports only Mesa 25.0 or later on AMD cards"),
             "Vulkan 1.2": (fault("NVIDIA", (999, 0), (1, 2)).split(",")[0], "CARD TOO OLD"),
             "a missing function": (fault("Intel", (99, 0), missing=["VK_KHR_load_store_op_none"]).split(",")[0], "CARD TOO OLD"),
             "one good card of two": (report.card_warning([("a", "NVIDIA", (999, 0), (1, 4), set()),
                                                           ("b", "Intel", (1, 0), (1, 4), set())]), ""),
             "no card": ("no Vulkan driver" in report.card_warning([]), True)}
    for maker, need in report.NEED.items():
        below = need[:-1] + (need[-1] - 1,) if need[-1] else (need[0] - 1, 99)
        cases[f"{maker} {need}"], cases[f"{maker} {below}"] = (fault(maker, need), ""), (fault(maker, below).split(",")[0], "DRIVER TOO OLD")
    for version, verdict in ((report.DXVK, "new"), (report.DXVK[:-1] + (report.DXVK[-1] - 1,), "old"), ((), "unknown")):
        folder = scratch()
        if version:
            write(folder + "/files/lib/wine/dxvk/version", f" 4e89ac38 dxvk (v{'.'.join(map(str, version))}-1-g4e89ac388)\n")
        cases[f"DXVK {version}"] = (report.proton_verdict(folder), verdict)
    return differences(cases)


def check_log(_):
    """gpu_awake.py warns only when the last start of Moko paints with the processor, and the user did not choose that.
    The lines are copies of lines of Moko 1.0.0."""
    import gpu_awake
    start = r'{"time":"2026-12-15T17:38:42.477Z","kind":"build","detail":"{\"version\":\"1.0.0\",\"channel\":\"stable\"}"}'
    webgpu = (r'{"time":"2026-12-15T17:38:46.980Z","kind":"graphics","detail":"[moko-graphics] {\"event\":\"state\",'
              r'\"topic\":\"webgpu\",\"state\":\"%s\",\"vendor\":\"%s\"}"}')
    cpu = r'{"time":"2026-12-15T18:24:13.237Z","kind":"startup-timing","detail":"{\"process\":\"renderer\",\"stage\":\"backend-cpu\"}"}'
    cases = {"the card": (gpu_awake.last_start([start, webgpu % ("ready", "nvidia")])["card"], "nvidia"),
             "only the last start": (gpu_awake.last_start([start, webgpu % ("no-adapter", ""), start, webgpu % ("ready", "amd")])["card"], "amd")}
    for label, line, lost in (("llvmpipe", webgpu % ("ready", ""), True), ("no adapter", webgpu % ("no-adapter", ""), True),
                              ("Software, chosen in Moko", webgpu % ("software-mode", ""), False), ("the state is lost", cpu, True)):
        cases[label] = (gpu_awake.card_lost(gpu_awake.last_start([start, line])["card"]), lost)
    return differences(cases)


def check_pen_events(_):
    """pen_fix.py turns XCloseDevice into XNoOp once. A second run changes nothing. A file with another count stays as it
    is. A link to the file of Steam becomes a file, and the file of Steam stays."""
    import pen_fix
    folder = scratch()
    steam, driver, odd = folder + "/steam.so", folder + "/winex11.so", folder + "/odd.so"
    write(steam, b"head" + pen_fix.OLD + b"tail")
    write(odd, b"head" + pen_fix.OLD * 2)
    os.symlink(steam, driver)
    runs = [pen_fix.keep_pen_events(driver), pen_fix.keep_pen_events(driver)]
    try:
        runs.append(pen_fix.keep_pen_events(odd))
    except SystemExit:
        runs.append("refused")
    return differences({"runs": (runs, ["done", "already there", "refused"]),
                        "files": ([data(steam), data(driver), data(odd)],
                                  [b"head" + pen_fix.OLD + b"tail", b"head" + pen_fix.NEW + b"tail", b"head" + pen_fix.OLD * 2])})


def check_pen_library(_):
    """The wintab32.dll of pen_fix.py offers the functions of the one of Wine, with the same numbers, as objdump reads
    them. It needs objdump and a Proton on this computer."""
    if not WINTABS or not shutil.which("objdump"):
        return "SKIP: no objdump, or no Proton with a wintab32.dll"
    import pen_fix
    folder = scratch()
    pen_fix.pen_for_other_windows(WINTABS[0], folder)

    def functions(path):
        table = run(["objdump", "-p", path]).stdout.split("[Ordinal/Name Pointer] Table")[-1]
        return sorted(re.findall(r"\+base\[\s*(\d+)\]\s+\w+ (\w+)$", table, re.M))        # [   2] +base[  22]  0000 WTClose
    wine = functions(WINTABS[0])
    return differences({"functions of Wine found": (len(wine) > 10, True), "functions": (functions(folder + "/wintab32.dll"), wine),
                        "the copy of the one of Wine": (data(f"{folder}/{pen_fix.REAL}.dll") == data(WINTABS[0]), True),
                        "files": (sorted(os.listdir(folder)), sorted(["wintab32.dll", pen_fix.REAL + ".dll"]))})


def check_lnk(_):
    """shortcut_args.py sets the arguments of a Windows shortcut and reads them back. The other parts stay."""
    def string(s):
        units = (s + "\0").encode("utf-16-le")                  # Wine writes a closing zero
        return struct.pack("<H", len(units) // 2) + units
    flags = 0x01 | 0x02 | 0x04 | 0x10 | 0x20 | 0x40 | 0x80     # ID list, link info, name, folder, arguments, icon, UTF-16
    head = struct.pack("<I16sI", 0x4C, bytes(16), flags).ljust(76, b"\0") + b"\4\0ids!" + struct.pack("<I", 8) + b"info"
    path, new = scratch() + "/Moko.lnk", "--a --b=ü 🎨"                # 🎨 is 2 UTF-16 units
    write(path, head + string("Moko") + string("C:\\work") + string("--old") + string("C:\\icon.ico"))
    run([sys.executable, HERE + "/shortcut_args.py", path, new])
    return differences({"read back": (run([sys.executable, HERE + "/shortcut_args.py", path]).stdout, f"shortcut arguments: {new}\n"),
                        "file": (data(path), head + string("Moko") + string("C:\\work") + string(new) + string("C:\\icon.ico")),
                        "files": (os.listdir(os.path.dirname(path)), ["Moko.lnk"])})


def made_up_moko():
    """A Moko folder with links to a folder and a disk of the user, its two scripts, and a gio that moves to a folder."""
    root = scratch()
    m = root + "/m"
    for path in (root + "/real/picture.png", root + "/disk/file", m + "/proton/version"):
        write(path, "mine")
    os.makedirs(m + "/compat/pfx/drive_c/users/steamuser")
    os.makedirs(m + "/compat/pfx/dosdevices")
    os.symlink(root + "/real", m + "/compat/pfx/drive_c/users/steamuser/Documents")
    os.symlink(root + "/disk", m + "/compat/pfx/dosdevices/d:")
    for name in ("moko", "uninstall-moko"):
        shutil.copy(os.path.join(HERE, name), m)
        os.chmod(f"{m}/{name}", 0o755)             # as install.sh makes them
    write(root + "/bin/gio", '#!/bin/sh\n[ -z "$GIO_FAIL" ] && mkdir -p "$TRASH" && mv "$2" "$TRASH/$(date +%N)"\n')
    os.chmod(root + "/bin/gio", 0o755)
    return root, m, dict(PATH=f"{root}/bin:{os.environ['PATH']}", TRASH=root + "/trash")


def check_uninstall(_):
    """uninstall-moko moves the Moko folder to the trash, never a file behind a link. A file of the user stays in the
    folder. The answer no moves nothing. A move that fails, and a folder that is not a Moko folder, end with exit 1."""
    whole, cases = ["compat", "moko", "proton", "uninstall-moko"], {}

    def targets(root):                              # each path behind the links, with its file number
        return sorted((p, os.lstat(p).st_ino) for folder in ("real", "disk") for p in glob.glob(f"{root}/{folder}/**", recursive=True))
    for label, answer, fail, want in (("only Moko", "--yes", "", (0, [])), ("a file of the user", "--yes", "", (0, ["notes.txt"])),
                                      ("the answer no", "", "", (0, whole)), ("gio fails", "--yes", "1", (1, whole))):
        root, m, env = made_up_moko()
        before = targets(root)
        if label == "a file of the user":
            write(m + "/notes.txt", "mine")
        done = run(["bash", m + "/uninstall-moko", answer], "no\n", GIO_FAIL=fail, **env)
        cases[label] = ((done.returncode, sorted(os.listdir(m)) if os.path.isdir(m) else [], targets(root) == before, "NOT" in done.stdout),
                        want + (True, bool(fail)))
    other = scratch()
    shutil.copy(HERE + "/uninstall-moko", other)
    cases["no Moko folder"] = (run(["bash", other + "/uninstall-moko", "--yes"]).returncode, 1)
    return differences(cases)


def check_open(_):
    """A Moko counts as open only for the Moko folder in its STEAM_COMPAT_DATA_PATH: for moko --is-open, for
    moko_windows() and for uninstall-moko, which then moves nothing."""
    import gpu_awake
    root, mine, env = made_up_moko()
    other = scratch()
    shutil.copy(HERE + "/moko", other)
    fake = subprocess.Popen(["bash", "-c", 'exec -a "$0" sleep 30', EXE], env=dict(os.environ, STEAM_COMPAT_DATA_PATH=mine + "/compat"))
    try:
        for _ in range(100):                        # until bash has become the made-up Moko
            if data(f"/proc/{fake.pid}/cmdline").startswith(EXE.encode()):
                break
            time.sleep(0.05)
        return differences({
            "moko_windows() of mine, of other": ((len(gpu_awake.moko_windows(mine)), len(gpu_awake.moko_windows(other))), (1, 0)),
            "moko --is-open in mine, in other": ((run(["bash", mine + "/moko", "--is-open"]).returncode,
                                                  run(["bash", other + "/moko", "--is-open"]).returncode), (0, 1)),
            "uninstall-moko while open": ((run(["bash", mine + "/uninstall-moko", "--yes"], **env).returncode, sorted(os.listdir(mine))),
                                          (1, ["compat", "moko", "proton", "uninstall-moko"]))})
    finally:
        fake.kill()
        fake.wait()


STAND_IN = r'''import json, os, sys
if sys.argv[2:3] == [os.environ.get("STAND_IN_FAILS")]:
    sys.exit(3)
compat = os.environ["STEAM_COMPAT_DATA_PATH"]
user = compat + "/pfx/drive_c/users/steamuser"
if sys.argv[1:3] == ["run", "wineboot"]:
    for name in ("Documents", "Pictures", "Music", "Videos", "Desktop", "Downloads"):
        os.makedirs(f"{user}/{name}", exist_ok=True)
    os.makedirs(compat + "/pfx/dosdevices", exist_ok=True)
    open(compat + "/version", "w").write("stand-in")
elif sys.argv[2].lower().endswith("setup.exe"):
    for name in ("Moko.exe", "Uninstall Moko.exe"):
        os.makedirs(user + "/AppData/Local/Programs/Moko", exist_ok=True)
        open(f"{user}/AppData/Local/Programs/Moko/{name}", "w").write("stand-in")
elif sys.argv[2].endswith("Moko.exe"):
    json.dump([sys.argv[3:], os.environ.get("MOKO_CHECK", "")], open(compat + "/start.json", "w"))
'''


def check_install(_):
    """install.sh and moko with a stand-in Proton in a made-up Steam, in a Moko folder with a space, & and Cyrillic in its
    name. Without a setup file, install.sh makes nothing. When Proton fails, it names the step, and the next run completes.
    A damaged download goes away. A Windows folder becomes a link only when it is empty. A repair finds the folder without
    MOKO_HOME, keeps its Proton, and tells when the Proton of Steam is too old. report.py finds the folder and does not
    show the home folder. A start gives Proton each switch, and the switch and the variable of my-settings.sh, also when
    that file has a fault. MINE of uninstall-moko has each name in the Moko folder."""
    root = scratch()
    home = root + "/home"
    m, steam = home + "/Мій & Moko", home + "/.steam/steam/steamapps/common/Proton - Experimental"
    user = m + "/compat/pfx/drive_c/users/steamuser"
    downloads = home + "/Завантаження й інше"
    write(home + "/.config/user-dirs.dirs", 'XDG_DOWNLOAD_DIR="$HOME/Завантаження й інше"\nXDG_DOCUMENTS_DIR="$HOME/Docs"\n'
                                            'XDG_VIDEOS_DIR="$HOME/Vids"\n')
    write(home + "/Docs/picture.png", "mine")
    os.makedirs(home + "/Vids")
    write(downloads + "/Moko-1.0.1-windows-x64-setup.exe", "")               # 0 bytes: a download that still runs
    write(steam + "/proton", STAND_IN)
    write(steam + "/version", "1 stand-in")
    write(steam + "/files/lib/wine/dxvk/version", " 4e89ac38 dxvk (v3.2.1-1-g4e89ac388)\n")
    write(steam + "/files/bin/wineserver", "#!/bin/sh\n")
    os.chmod(steam + "/files/bin/wineserver", 0o755)
    env = dict(HOME=home, MOKO_SHARE=root + "/share")

    def install(*args, **more):
        done = run(["bash", HERE + "/install.sh", *args], **env, **more)
        return done.returncode, done.stdout.rstrip().rsplit("\n", 1)[-1][:5], done.stdout
    rc, last, out = install(MOKO_HOME=m)
    cases = {"no setup file": ((rc, "There is no Moko setup file" in out, os.path.exists(m)), (1, True, False))}
    write(downloads + "/Moko-1.0.0-windows-x64-setup.exe", "stand-in")
    cases["the newest setup file"] = (run(["bash", HERE + "/moko", "--setup-file"], **env).stdout.strip(),
                                      downloads + "/Moko-1.0.0-windows-x64-setup.exe")
    rc, last, out = install(MOKO_HOME=m, STAND_IN_FAILS="wineboot")
    cases["Proton fails"] = ((rc != 0, out.rstrip().rsplit("\n", 1)[-1].split(".")[0]), (True, "Stopped at this step: make the Windows folder of Moko"))
    write(root + "/bin/curl", '#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = -o ] && echo damaged > "$2"; shift; done\n')
    os.chmod(root + "/bin/curl", 0o755)
    rc, last, out = install("--web", MOKO_HOME=root + "/web", PATH=f"{root}/bin:{os.environ['PATH']}")
    cases["a damaged download"] = ((rc, "damaged, so it is deleted" in out, {"proton", "proton.tar.gz"} & set(os.listdir(root + "/web"))),
                                   (1, True, set()))
    rc, last, out = install(MOKO_HOME=m)
    links = [os.path.realpath(f"{user}/{n}") if os.path.islink(f"{user}/{n}") else "a folder" for n in ("Documents", "Music", "Videos")]
    cases["install"] = ((rc, last, links), (0, "Done.", [home + "/Docs", "a folder", home + "/Vids"]))
    os.remove(user + "/Videos")
    write(user + "/Videos/clip.mp4", "mine")
    write(steam + "/files/lib/wine/dxvk/version", " 4e89ac38 dxvk (v3.2.0-1-g4e89ac388)\n")
    rc, last, out = install()
    cases["repair"] = ((rc, last, "Steam is too old" in out, os.listdir(user + "/Videos"), os.path.exists(home + "/.local/share/moko-wine")),
                       (0, "Done.", True, ["clip.mp4"], False))
    cases["repair with --web"] = ("--web changes nothing" in install("--web")[2], True)
    report = run([sys.executable, HERE + "/report.py"], **env).stdout
    cases["report.py"] = (("1 stand-in" in report, home in report), (True, False))
    write(m + "/gpu_awake.py", "import os, sys\nos.execvp(sys.argv[1], sys.argv[1:])\n")      # starts Moko, does not watch
    write(m + "/my-settings.sh", "export MOKO_CHECK=yes\nSWITCHES+=(--added)\nif then\n")       # the last line is a fault
    run(["bash", m + "/moko", home + "/Docs/picture.png"], **env)
    with open(m + "/compat/start.json") as f:
        cases["start"] = (json.load(f) + [os.path.exists(m + "/start.log")],
                          [array("moko", "SWITCHES") + ["--added", "--", "Z:" + home.replace("/", "\\") + "\\Docs\\picture.png"], "yes", True])
    cases["names that MINE does not have"] = (sorted(set(os.listdir(m)) - set(array("uninstall-moko", "MINE"))), [])
    return differences(cases)


CODE = [name for name in sources() if is_code(name)]
TESTS = ([(check_syntax, name) for name in CODE] + [(check_header, name) for name in CODE]
         + [(check_map, name) for name in sources()]
         + [(check, None) for check in (check_headings, check_facts, check_copies, check_readme, check_links, check_report, check_log,
                                        check_pen_events, check_pen_library, check_lnk, check_uninstall, check_open,
                                        check_install)])


def main():
    passed = counted = 0
    try:
        for check, target in TESTS:
            try:
                problem = check(target)
            except Exception as error:              # a check that breaks is a failed check, with its reason
                problem = f"{type(error).__name__}: {error}"
            state = "SKIP" if str(problem).startswith("SKIP: ") else "FAIL" if problem else "OK"
            counted, passed = counted + (state != "SKIP"), passed + (state == "OK")
            print(f"[{state}] {check.__name__[6:]} {target or ''}".rstrip() + (f": {problem}" if problem else ""))
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)
    print(f"PASSED {passed}/{counted}")
    sys.exit(passed != counted or not counted)


if __name__ == "__main__":
    main()
