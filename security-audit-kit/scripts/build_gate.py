"""Build gate: checks the folder people will really receive (staged, packed-out or installed), not the source.

Source can be clean while the build carries a settings file, a private key, the project's history or source maps.
Checks: private files by name, private-key text, secrets (gitleaks on the folder), and, with --compare, that every
file matches the hashes recorded for the reviewed build.

Usage:  python build_gate.py FOLDER [--record FILE]      write the file hashes to FILE after a clean result
        python build_gate.py FOLDER --compare FILE       an installed copy must match the recorded build
        python build_gate.py FOLDER --allow GLOB ...     a file a person decided to ship although its name looks private
        python build_gate.py --selftest
Exit: 0 clean, 1 finding, 2 did not run. Stdlib only.
"""
import fnmatch
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deps_check import only  # noqa: E402
from scan_gate import CLEAN, FINDING, LEAK_CODE, NOT_RUN, last, run  # noqa: E402

PRIVATE = [".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "id_rsa*", "id_ed25519*", ".git",
           ".npmrc", ".pypirc", ".netrc", "*.map", "*.pdb", "*.sql", "*.bak", "*.log", "credentials*.json",
           "service-account*.json", ".dev.vars", "scan-gate.json", "*.kdbx"]
KEY_TEXT = b"PRIVATE KEY-----"


def files_of(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file())


def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files_of(folder)}


def gate(folder, compare=None, allow=(), runner=run):
    """[(state, message)]"""
    folder = Path(folder)
    if not folder.is_dir():
        return [(NOT_RUN, f"{folder} is not a folder")]
    files = files_of(folder)
    if not files:
        return [(NOT_RUN, f"{folder} is empty: nothing was checked")]
    out = []
    for p in files:
        rel = p.relative_to(folder)
        name = rel.as_posix()
        if any(fnmatch.fnmatch(name, a) for a in allow):
            continue
        hit = next((g for part in rel.parts for g in PRIVATE if fnmatch.fnmatch(part.lower(), g)), None)
        if hit:
            out.append((FINDING, f"{name}: private or internal file in the build ({hit})"))
        elif KEY_TEXT in p.read_bytes():
            out.append((FINDING, f"{name}: contains a private key"))
    try:
        with tempfile.TemporaryDirectory() as t:
            report = Path(t) / "r.json"
            code, _, err = runner(["gitleaks", "dir", ".", "--redact", "--no-banner", "--ignore-gitleaks-allow", f"--exit-code={LEAK_CODE}",
                                   "--report-format=json", f"--report-path={report}"], folder)
            if code == LEAK_CODE:
                rows = json.loads(report.read_text(encoding="utf-8") or "[]") if report.is_file() else []
                out += [(FINDING, f"{r.get('File')}:{r.get('StartLine')}: secret ({r.get('RuleID')})") for r in rows] \
                    or [(FINDING, "secret found, location not reported")]
            elif code:
                out.append((NOT_RUN, f"gitleaks ended with code {code}: {last(err)}"))
    except Exception as e:
        out.append((NOT_RUN, f"secret scan: {e}"))
    if compare:
        try:
            want = json.loads(Path(compare).read_text(encoding="utf-8"))
            have = hashes(folder)
            if not want:
                raise ValueError("the record is empty")
            out += [(FINDING, f"{f}: differs from the reviewed build") for f in sorted(want) if f in have and have[f] != want[f]]
            out += [(FINDING, f"{f}: missing from this copy") for f in sorted(set(want) - set(have))]
            out += [(FINDING, f"{f}: not part of the reviewed build") for f in sorted(set(have) - set(want))]
        except (OSError, ValueError, TypeError) as e:
            out.append((NOT_RUN, f"comparison: {e}"))
    return out


def verdict(rows):
    states = {s for s, _ in rows}
    return NOT_RUN if NOT_RUN in states else FINDING if FINDING in states else CLEAN


def selftest():
    ok = lambda cmd, cwd: (0, "", "")
    with tempfile.TemporaryDirectory() as t:
        build = Path(t) / "build"
        build.mkdir()
        assert verdict(gate(build, runner=ok)) == NOT_RUN, "an empty folder is not a pass"
        (build / "app.js").write_text("run()\n", encoding="utf-8")
        assert verdict(gate(build, runner=ok)) == CLEAN
        assert verdict(gate(build)) in (CLEAN, NOT_RUN)
        assert verdict(gate(build, runner=lambda c, d: (LEAK_CODE, "", ""))) == FINDING
        assert verdict(gate(build, runner=lambda c, d: (1, "", "x"))) == NOT_RUN
        assert verdict(gate(build, runner=lambda c, d: (0 if "--ignore-gitleaks-allow" in c else 1, "", ""))) == CLEAN
        for bad in (["--compare", "r.json", str(build)], ["--allow", "x", str(build)], [str(build), "--compar", "r.json"], []):
            assert main(bad) == NOT_RUN, bad
        assert verdict(gate(build, runner=lambda c, d: run(["no-such-scanner"], d))) == NOT_RUN
        record = Path(t) / "record.json"
        record.write_text(json.dumps(hashes(build)), encoding="utf-8")
        assert verdict(gate(build, record, runner=ok)) == CLEAN
        (build / "app.js").write_text("changed()\n", encoding="utf-8")
        assert verdict(gate(build, record, runner=ok)) == FINDING
        assert verdict(gate(build, Path(t) / "none.json", runner=ok)) == NOT_RUN
        (build / "conf").mkdir()
        (build / "conf" / ".env").write_text("A=1\n", encoding="utf-8")
        assert verdict(gate(build, runner=ok)) == FINDING
        assert verdict(gate(build, allow=["conf/.env"], runner=ok)) == CLEAN
        (build / "note.txt").write_bytes(b"-----BEGIN " + KEY_TEXT)
        assert verdict(gate(build, allow=["conf/.env"], runner=ok)) == FINDING
    print("selftest OK: private file, private key, leaked secret, changed file, empty folder and missing scanner all block")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        selftest()
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    allow = [a for i, a in enumerate(argv) if i and argv[i - 1] == "--allow"]
    try:
        only(argv, {"--record", "--compare", "--allow"}, free=1)
        if not argv or argv[0].startswith("-"):
            raise ValueError("give the build folder first")
        rows = gate(argv[0], opt("--compare"), allow)
        v = verdict(rows)
        for s, m in rows:
            print(f"{'FINDING' if s == FINDING else 'DID NOT RUN'}: {m}")
        for a in allow:
            print(f"allowed by a person: {a}")
        if v == CLEAN and opt("--record"):
            Path(opt("--record")).write_text(json.dumps(hashes(Path(argv[0])), indent=1), encoding="utf-8")
            print("hashes recorded")
    except Exception as e:
        print(f"DID NOT RUN: {e}")
        v = NOT_RUN
    print({CLEAN: "RESULT: the build folder is clean.", FINDING: "RESULT: BLOCKED, do not hand this build over.",
           NOT_RUN: "RESULT: BLOCKED, the check did not run. It is not a pass."}[v])
    return v


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
