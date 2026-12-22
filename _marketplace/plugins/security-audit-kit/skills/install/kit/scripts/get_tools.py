"""Get tools: downloads the security programs from their official source, checks each file, puts it in place.

Without --install it only looks: what is here, what is missing, from where it would come and how big it is.
Run --install only after a person said yes to that list. Never needs administrator rights, never starts an app.

Usage:  python get_tools.py                             show the list, download nothing
        python get_tools.py --install core              the three programs the commit gate needs
        python get_tools.py --install core zap procmon  names from the list
        python get_tools.py --selftest
Options: --bin DIR (command-line programs, default ~/.local/bin), --apps DIR (the rest, default ~/security-tools)
Exit: 0 everything asked for is ready, 2 something is missing or was refused. Without --install: about the three core ones.
Stdlib only. The files are checked against the SHA-256 published with the release, kept below; Procmon has none, so its
Microsoft signature is checked instead. A new version means a new row here, taken from the official release page.
"""
import hashlib
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

READY, MISSING = 0, 2
CORE = ("gitleaks", "semgrep", "osv-scanner")
GL = "https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_"
OSV = "https://github.com/google/osv-scanner/releases/download/v2.7.0/osv-scanner_"
ZAP = ("https://github.com/zaproxy/zaproxy/releases/download/v2.17.0/ZAP_2.17.0_Crossplatform.zip", 273,
       "94c8f767b1c2e94f0db66b3ae56514d5e3f5a728ee1b6c798e0c8fe2d61fbff0")
SI = ("https://github.com/winsiderss/systeminformer/releases/download/v4.0.26241.138/systeminformer-4.0.26241.138-bin.zip", 21,
      "3e12cc4f1ffa1cc34ab9202a9dfe410724cb8b68aaf2efa43c01d3705b27219e")
PM = ("https://download.sysinternals.com/files/ProcessMonitor.zip", 7, "signature")
WIN = (("windows", "x64"), ("windows", "arm64"))
# name: version, kind, job, {(system, machine): (address, MB, sha256)}
TOOLS = {
    "gitleaks": ("8.30.1", "bin", "keys and passwords in files and history", {
        ("windows", "x64"): (GL + "windows_x64.zip", 8, "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"),
        ("windows", "arm64"): (GL + "windows_arm64.zip", 8, "b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f"),
        ("linux", "x64"): (GL + "linux_x64.tar.gz", 8, "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"),
        ("linux", "arm64"): (GL + "linux_arm64.tar.gz", 8, "e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080"),
        ("darwin", "x64"): (GL + "darwin_x64.tar.gz", 8, "dfe101a4db2255fc85120ac7f3d25e4342c3c20cf749f2c20a18081af1952709"),
        ("darwin", "arm64"): (GL + "darwin_arm64.tar.gz", 8, "b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5")}),
    "semgrep": ("1.186.0", "python", "risky code", None),
    "osv-scanner": ("2.7.0", "bin", "packages with published holes", {
        ("windows", "x64"): (OSV + "windows_amd64.exe", 56, "9964ed64ec9a387391eb4cc006ad5c531154821aef29b793e02c448de4686438"),
        ("windows", "arm64"): (OSV + "windows_arm64.exe", 52, "3e630381c1f1fd3c9c4d447e6ff2ef6c737083371722773db8337eead0f97962"),
        ("linux", "x64"): (OSV + "linux_amd64", 55, "160c6253e2922e9e0a6a9771c5c4c40a4b3c6090b34a3cdd5e80c96cc2e4218b"),
        ("linux", "arm64"): (OSV + "linux_arm64", 51, "4061ef4c021ed3c47f203b818f337e351336cc5cd67c0274fc36bd1dfc728dd7"),
        ("darwin", "x64"): (OSV + "darwin_amd64", 56, "e82c5df7ab0a42dff29a1cd0660711447b56b4c0483ff66ad8634df10fd81a45"),
        ("darwin", "arm64"): (OSV + "darwin_arm64", 53, "d4926ef8da134332543be276dff157e4c170f99ad91fc48e89448a8816bdf70b")}),
    "zap": ("2.17.0", "app", "tests the running web app; needs Java 17 or newer",
            {(s, m): ZAP for s in ("windows", "linux", "darwin") for m in ("x64", "arm64")}),
    "mitmproxy": ("12.3.2", "python", "shows what the app sends out", None),
    "procmon": ("current", "app", "shows what an installed Windows app writes", {k: PM for k in WIN}),
    "system-informer": ("4.0.26241.138", "app", "watches a running Windows app", {k: SI for k in WIN}),
}
MAIN_FILE = {"zap": ("zap.bat", "zap.sh"), "procmon": ("Procmon64.exe",), "system-informer": ("SystemInformer.exe",)}


class Refused(Exception):
    pass


def here():
    machine = platform.machine().lower()
    return platform.system().lower(), {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(machine, machine)


def out_of(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, r.stdout + r.stderr


def java_ok():
    exe = shutil.which("java")
    m = re.search(r'version "(\d+)', out_of([exe, "-version"])[1]) if exe else None
    return bool(m) and int(m[1]) >= 17


def status(name, bindir, apps):
    """(ready, note)"""
    version, kind, _, _ = TOOLS[name]
    if kind == "app":
        found = [p for n in MAIN_FILE[name] for p in apps.glob(f"{name}-*/**/{n}")]
        if not found:
            return False, "not here"
        if name == "zap" and not java_ok():
            return False, f"downloaded ({found[0].parent}) but cannot start: Java 17 or newer is missing"
        return True, str(found[0])
    exe = shutil.which(name)
    if not exe:
        local = shutil.which(name, path=str(bindir))
        return False, f"in {bindir}, but that folder is not on the PATH, so the gate cannot find it" if local else "not here"
    code, text = out_of([exe, "version" if name == "gitleaks" else "--version"])
    m = re.search(r"\d+\.\d+\.\d+", text)
    if code or not m:
        return False, f"{exe} does not start"
    return True, m[0] + ("" if m[0] == version else f" (this kit was tested with {version})")


def fetch(url, limit_mb):
    with urllib.request.urlopen(url, timeout=60) as r:                # a fixed https address from the table above
        data = r.read((limit_mb * 2 + 5) * 1024 * 1024 + 1)
    if len(data) > (limit_mb * 2 + 5) * 1024 * 1024:
        raise Refused("the file is much bigger than expected")
    return data


def signed_by_microsoft(folder):
    for exe in folder.rglob("*.exe"):
        code, text = out_of(["powershell", "-NoProfile", "-Command",
                             "$s = Get-AuthenticodeSignature -LiteralPath '" + str(exe).replace("'", "''") + "';"
                             "\"$($s.Status)|$($s.SignerCertificate.Subject)\""])
        if code or not re.match(r"Valid\|.*\bO=Microsoft Corporation\b", text.strip()):
            raise Refused(f"{exe.name} has no valid Microsoft signature")


def member(data, url, name):
    """The program itself out of the downloaded file."""
    if url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return z.read(name + ".exe")
    if url.endswith(".tar.gz"):
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            return t.extractfile(name).read()
    return data


def move(src, dst):
    for left in range(9, -1, -1):                                     # an antivirus may hold a new file for a moment
        try:
            return os.replace(src, dst)
        except PermissionError:
            if not left:
                raise
            time.sleep(1)


def install(name, bindir, apps, get=fetch, where=None, verify=signed_by_microsoft):
    version, kind, _, files = TOOLS[name]
    if kind == "python":
        pip = next(([exe, *rest] for tool, *rest in (("uv", "tool", "install"), ("pipx", "install")) if (exe := shutil.which(tool))), None)
        if not pip:
            raise Refused("needs uv or pipx, and neither is here")
        code, text = out_of([*pip, f"{name}=={version}"])
        if code:
            raise Refused("install failed: " + (text.strip().splitlines() or ["no reason given"])[-1][:200])
        return
    row = files.get(where or here())
    if not row:
        raise Refused("no official file for this computer")
    url, size, sha = row
    data = get(url, size)
    if sha != "signature" and hashlib.sha256(data).hexdigest() != sha:
        raise Refused("the file does not match its published SHA-256; nothing was kept")
    home = bindir if kind == "bin" else apps
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home, ignore_cleanup_errors=True) as t:
        if kind == "bin":
            ext = ".exe" if (where or here())[0] == "windows" else ""
            new = Path(t) / "new"
            new.write_bytes(member(data, url, name))
            new.chmod(0o755)
            move(new, bindir / (name + ext))
            return
        new = Path(t) / "new"
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(new)
        if sha == "signature":
            verify(new)
        for sh in new.rglob("*.sh"):
            sh.chmod(0o755)
        target = apps / f"{name}-{version}"
        if target.exists():
            raise Refused(f"{target} is already there; a person decides what to do with it")
        move(new, target)


def selftest():
    global TOOLS
    assert set(CORE) <= set(TOOLS)
    for name, (_, _, _, files) in TOOLS.items():
        for url, mb, sha in (files or {}).values():
            assert url.startswith("https://") and mb and (sha == "signature" or re.fullmatch(r"[0-9a-f]{64}", sha)), name
    box = io.BytesIO()
    with zipfile.ZipFile(box, "w") as z:
        z.writestr("gitleaks.exe", "program")
        z.writestr("../../escape.txt", "x")
        z.writestr("Procmon64.exe", "program")
    data, keep = box.getvalue(), TOOLS
    win, sha = ("windows", "x64"), hashlib.sha256(data).hexdigest()
    row = lambda kind, s: ("1.0.0", kind, "", {win: ("https://x.test/a.zip", 1, s)})

    def tried(name, bindir, apps, **kw):
        try:
            install(name, bindir, apps, get=lambda u, m: data, where=kw.pop("where", win), **kw)
            return True
        except Refused:
            return False

    def unsigned(folder):
        raise Refused("no signature")
    with tempfile.TemporaryDirectory() as t:
        b, a = Path(t) / "in" / "bin", Path(t) / "in" / "apps"
        try:
            TOOLS = {**keep, "gitleaks": row("bin", "0" * 64), "procmon": row("app", "signature")}
            assert not tried("gitleaks", b, a) and not b.exists(), "a changed file is not kept"
            assert not tried("gitleaks", b, a, where=("plan9", "x64")), "unknown computer"
            assert not tried("procmon", b, a, verify=unsigned) and not list(a.glob("procmon*")), "unsigned: not kept"
            assert tried("procmon", b, a, verify=lambda f: None) and status("procmon", b, a)[0]
            assert not tried("procmon", b, a, verify=lambda f: None), "an existing folder is not overwritten"
            assert not list(Path(t).glob("escape.txt")) and not list(Path(t, "in").glob("escape.txt")), "stays in its folder"
            TOOLS["gitleaks"] = row("bin", sha)
            assert tried("gitleaks", b, a) and (b / "gitleaks.exe").read_text() == "program"
        finally:
            TOOLS = keep
        assert not status("system-informer", b, a)[0]
        for bad in (["--install"], ["--install", "nmap"], ["--instal", "core"], ["core"], ["--bin"]):
            assert main(bad) == MISSING, bad
    print("selftest OK: a changed, unsigned or unknown file is refused, nothing leaves its folder, a mistyped option stops")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        selftest()
        return READY
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return READY
    want, bindir, apps, i = None, Path.home() / ".local" / "bin", Path.home() / "security-tools", 0
    while i < len(argv):
        if argv[i] in ("--bin", "--apps") and i + 1 < len(argv):
            folder = Path(argv[i + 1]).expanduser().resolve()
            bindir, apps = (folder, apps) if argv[i] == "--bin" else (bindir, folder)
            i += 1
        elif argv[i] == "--install" and want is None:
            want = []
        elif want is not None and (argv[i] == "core" or argv[i] in TOOLS):
            want += CORE if argv[i] == "core" else [argv[i]]
        else:
            print(f"DID NOT RUN: not understood: {argv[i]}. Names: core, {', '.join(TOOLS)}")
            return MISSING
        i += 1
    if want == []:
        print(f"DID NOT RUN: say what to install: core, {', '.join(TOOLS)}")
        return MISSING
    worst = READY
    for name in dict.fromkeys(want or TOOLS):
        version, kind, job, files = TOOLS[name]
        row = (files or {}).get(here())
        try:
            ready, note = status(name, bindir, apps)
            if want and not ready and note == "not here":
                print(f"getting {name} {version} ...", flush=True)
                install(name, bindir, apps)
                ready, note = status(name, bindir, apps)
        except Exception as e:                                        # no answer is not a pass
            ready, note = False, f"REFUSED: {e}" if isinstance(e, Refused) else f"DID NOT RUN: {type(e).__name__}: {e}"
        source = "PyPI" if kind == "python" else f"{row[0]} ({row[1]} MB)" if row else "nothing for this computer"
        print(f"[{'ready' if ready else 'MISSING'}] {name}: {note}\n    {job}" + ("" if ready else f"\n    source: {source}, version {version}"))
        if not ready and (want or name in CORE):
            worst = MISSING
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
