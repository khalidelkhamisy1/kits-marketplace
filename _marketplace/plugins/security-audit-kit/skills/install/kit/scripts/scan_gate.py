"""Security scan gate: runs before every commit and again on the server. Only a clean result lets the change through.

Four checks: secrets (gitleaks), risky code (semgrep), known-vulnerable dependencies (osv-scanner), new dependencies
(deps_check.py, next to this file). Each one ends in exactly one of three states:
  clean        it ran and found nothing
  FINDING      it ran and found something
  DID NOT RUN  missing program, crash, timeout, unreadable answer, or nothing was actually scanned
Both FINDING and DID NOT RUN block. A scanner that is not installed is never a pass.

Usage:  python scan_gate.py                  staged files (the pre-commit hook runs this)
        python scan_gate.py --all [--base REF]   the whole project (server check, release). New packages are the ones
                                         added since REF; without --base every package in use must exist and be approved
        python scan_gate.py --selftest
Options: --hook (from the commit hook: a commit that only changes its message has nothing to scan), --root DIR, --config FILE (default: scan-gate.json in the project root)
Config:
  "semgrep_configs": ["p/default"]           rule packs or rule files
  "no_dependencies": false                   true only when the project really uses no packages
  "off": {"semgrep": "reason"}               a check a person chose to turn off; secrets cannot be turned off
  "accepted": {"tools/x.py": {"rule-name": "reason"}}   one finding a person looked at and accepted;
                                             the rule "not-read" accepts a file the scanner cannot read (globs work)
  plus the deps_check.py settings
Comments in the code that tell a scanner to look away (nosemgrep, gitleaks:allow) are ignored: the writer of the code
does not get to approve it. Accepted findings live in the settings file, with a reason.
Exit: 0 clean, 1 finding, 2 at least one check did not run. Secret values are never printed. Stdlib only.
"""
import contextlib
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deps_check  # noqa: E402

CLEAN, FINDING, NOT_RUN = 0, 1, 2
LABEL = {CLEAN: "clean", FINDING: "FINDING", NOT_RUN: "DID NOT RUN"}
LEAK_CODE = 10          # gitleaks uses 1 for leaks and for its own errors; a separate code tells them apart
TIMEOUT = 600
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".rb", ".php", ".cs", ".c",
            ".cpp", ".rs", ".swift", ".scala", ".sh", ".bash", ".lua", ".ex", ".exs", ".sol"}
SHALLOW = {".vue", ".svelte", ".astro", ".ps1", ".psm1", ".dart"}      # semgrep opens these with its general rules only
DEP_FILE = re.compile(r"(^|/)([^/]*(lock|shrinkwrap)[^/]*|go\.(mod|sum)|[^/]*\.deps\.json|conan[^/]*|renv\.lock"
                      r"|verification-metadata\.xml|osv-scanner\.toml)$", re.I)
PLAIN = {
    ("secrets", FINDING): "A password or key is written in the files. Saving is blocked. Ask for it to be removed and "
                          "replaced at its source, because it may already be copied.",
    ("code", FINDING): "Risky code was found. Saving is blocked. Ask for each line below to be fixed.",
    ("known holes", FINDING): "A package in use has a published security hole. Ask for the version that fixes it.",
    ("new packages", FINDING): "A new package needs attention. Read the names below before saying yes.",
}
NOT_RUN_PLAIN = "This check did not run, so nobody knows if it is safe. It is not a pass. Ask for the check to be repaired."


def run(cmd, cwd):
    """(exit code, stdout, stderr). Raises when the program is missing or too slow."""
    exe = shutil.which(cmd[0])
    if not exe:
        raise RuntimeError(f"{cmd[0]} is not installed")
    try:
        r = subprocess.run([exe, *cmd[1:]], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=TIMEOUT, env={**os.environ, "PYTHONUTF8": "1"})
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"{cmd[0]} took more than {TIMEOUT} seconds") from e
    return r.returncode, r.stdout, r.stderr


def secrets(root, everything, runner):
    """Staged content always; with everything also the whole history."""
    state, rows = leaks(root, True, runner)
    if everything and deps_check.git(root, "rev-list", "-n", "1", "--all").strip():
        more, extra = leaks(root, False, runner)
        state, rows = max(state, more), rows + extra
    return state, rows


def leaks(root, staged, runner):
    with tempfile.TemporaryDirectory() as t:
        report = Path(t) / "r.json"
        common = ["--redact", "--no-banner", "--ignore-gitleaks-allow", f"--exit-code={LEAK_CODE}", "--report-format=json", f"--report-path={report}"]
        where = ["git", "--pre-commit", "--staged", "."] if staged else ["git", "."]
        code, _, err = runner(["gitleaks", *where, *common], root)
        rows = json.loads(report.read_text(encoding="utf-8") or "[]") if report.is_file() else []
    if code == LEAK_CODE:
        return FINDING, [f"{r.get('File')}:{r.get('StartLine')} ({r.get('RuleID')})" for r in rows] or ["location not reported"]
    if code == 0:
        return CLEAN, []
    return NOT_RUN, [f"gitleaks ended with code {code}: {last(err)}"]


def last(text):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1][:200] if lines else "no message"


@contextlib.contextmanager
def short_temp(root):
    """On Windows semgrep opens a local socket in the temp folder; sandboxed apps redirect that folder and the socket
    fails with "exited with code 2". Give it a folder inside the repo's git directory instead."""
    if os.name != "nt":
        yield
        return
    old = {k: os.environ.get(k) for k in ("TMP", "TEMP")}
    git_dir = deps_check.git(root, "rev-parse", "--absolute-git-dir").strip()
    with tempfile.TemporaryDirectory(prefix="sg", dir=git_dir, ignore_cleanup_errors=True) as t:
        os.environ.update(TMP=t, TEMP=t)
        try:
            yield
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def code_scan(root, target, files, configs, runner, accepted):
    wanted = [f for f in files if Path(f).suffix.lower() in CODE_EXT]
    if not files:
        return CLEAN, ["only deletions in this change"]
    args = [a for c in configs for a in ("--config", c if c.startswith(("p/", "r/")) else str((root / c).resolve()))]
    with short_temp(root):
        code, out, err = runner(["semgrep", "scan", "--error", "--json", "--quiet", "--metrics=off", "--no-git-ignore",
                                 "--disable-version-check", "--disable-nosem", *args, "."], target)
    if code not in (0, 1):
        return NOT_RUN, [f"semgrep ended with code {code}: {last(err or out)}"]
    try:
        data = json.loads(out)
        results, scanned = data["results"], {Path(p).as_posix() for p in data["paths"]["scanned"]}
    except (ValueError, KeyError, TypeError):
        return NOT_RUN, ["semgrep gave an answer that cannot be read"]
    hits, notes = [], []

    def reason(file, rule):
        return next((w for g, rules in accepted.items() if fnmatch.fnmatch(file, g)
                     and (w := str((rules or {}).get(rule) or "").strip())), "")
    for r in results:
        file, rule = Path(r["path"]).as_posix(), r["check_id"].rsplit(".", 1)[-1]
        why = reason(file, rule)
        (notes if why else hits).append(f"{file}:{r['start']['line']} ({rule})" + (f" accepted by a person: {why}" if why else ""))
    if hits or code == 1 and not results:
        return FINDING, hits or ["location not reported"]
    broken = [e for e in data.get("errors", []) if e.get("level") == "error"]
    if broken:
        return NOT_RUN, [f"semgrep could not finish: {str(broken[0].get('message'))[:200]}"]
    unread = sorted({Path(e["path"]).as_posix() for e in data.get("errors", []) if e.get("path")})
    blind = [f for f in unread if Path(f).suffix.lower() in CODE_EXT and not reason(f, "not-read")]
    if blind:
        return NOT_RUN, [f"{f}: the scanner could not read all of it. Fix the file, or a person accepts it as \"not-read\""
                         for f in blind]
    notes += [f"{f}: not fully read by the scanner" for f in unread]
    notes += [f"{f}: only general rules exist for this file type, have a person look" for f in files
              if Path(f).suffix.lower() in SHALLOW]
    missed = [f for f in wanted if f not in scanned]
    if wanted and len(missed) == len(wanted):
        return NOT_RUN, [f"semgrep scanned none of the {len(wanted)} code files; check its ignore list and rules"]
    return CLEAN, notes + [f"skipped by semgrep's ignore list: {len(missed)} of {len(wanted)} code files, first {missed[0]}"] if missed else notes


def known_holes(root, files, no_deps, runner):
    has = sorted(f for f in files if deps_check.kind(f))
    if no_deps:
        return (NOT_RUN, [f"the settings say the project uses no packages, but {has[0]} exists"]) if has else (CLEAN, [])
    with tempfile.TemporaryDirectory() as t:                  # the versions being saved, not the ones on the screen
        export(root, [f for f in files if deps_check.kind(f) or DEP_FILE.search(f)], Path(t))
        code, out, err = runner(["osv-scanner", "scan", "source", "--recursive", "--format=json", "."], t)
    if code == 0:
        return CLEAN, []
    if code == 1:
        rows = []
        try:
            for res in json.loads(out).get("results", []):
                for p in res.get("packages", []):
                    ids = [v["id"] for v in p.get("vulnerabilities", [])]
                    rows.append(f"{p['package']['name']} {p['package'].get('version', '')}: {', '.join(ids[:3])}")
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
        return FINDING, rows or ["details not readable; run osv-scanner by hand"]
    if code == 128:
        return NOT_RUN, ["osv-scanner found no packages to check. If the project really uses none, a person sets "
                         "no_dependencies to true"]
    return NOT_RUN, [f"osv-scanner ended with code {code}: {last(err)}"]


def export(root, files, target):
    """Write the staged version of these files into target."""
    subprocess.run(["git", "-C", str(root), "checkout-index", "-z", "--stdin", f"--prefix={target.as_posix()}/"],
                   input="\0".join(files), text=True, encoding="utf-8", capture_output=True, check=True)


def names(root, *args):
    return [f for f in deps_check.git(root, *args, "-z").split("\0") if f]


def gate(root, everything=False, base=None, cfg=None, runner=run, look=deps_check.lookup, hook=False):
    """[(check, state, [details])]"""
    cfg = cfg or {}
    off = cfg.get("off") or {}
    root = Path(deps_check.git(root, "rev-parse", "--show-toplevel").strip())
    tracked = names(root, "ls-files")
    files = tracked if everything else names(root, "diff", "--cached", "--name-only", "--diff-filter=ACMRT")
    out = []
    if not everything and not names(root, "diff", "--cached", "--name-only"):
        return [("changes", CLEAN, ["no file changes in this commit"])] if hook else \
            [("changes", NOT_RUN, ["nothing is staged, so nothing was checked. Stage the files, or use --all"])]

    def add(label, key, fn):
        if key in off and key != "secrets":
            out.append((label, CLEAN, [f"turned off by a person: {off[key]}"]) if str(off[key]).strip()
                       else (label, NOT_RUN, ["turned off without a reason"]))
            return
        try:
            state, rows = fn()
        except Exception as e:                                # any surprise is "did not run", never a pass
            state, rows = NOT_RUN, [str(e)[:300]]
        out.append((label, state, rows))

    with tempfile.TemporaryDirectory() as t:
        target = root
        if not everything:                                    # scan what will be saved, not what is on the screen
            target = Path(t)
            export(root, files, target)
            ignore = root / ".semgrepignore"
            if ignore.is_file():
                shutil.copy2(ignore, target / ".semgrepignore")
        add("secrets", "secrets", lambda: secrets(root, everything, runner))
        add("code", "semgrep", lambda: code_scan(root, target, files, cfg.get("semgrep_configs") or ["p/default"], runner, cfg.get("accepted") or {}))
        add("known holes", "osv", lambda: known_holes(root, tracked, cfg.get("no_dependencies") is True, runner))

    def new_packages():
        rows = deps_check.check(root, base if everything else "HEAD", cfg, look)
        return deps_check.worst(rows), [m for s, m in rows]
    add("new packages", "deps", new_packages)
    return out


def verdict(rows):
    states = {s for _, s, _ in rows}
    return NOT_RUN if NOT_RUN in states else FINDING if FINDING in states else CLEAN


def report(rows):
    for label, state, details in rows:
        print(f"[{LABEL[state]}] {label}")
        if state != CLEAN:
            print("    " + (PLAIN.get((label, state)) or NOT_RUN_PLAIN))
        for d in details[:20]:
            print(f"    - {d}")
        if len(details) > 20:
            print(f"    - and {len(details) - 20} more")
    v = verdict(rows)
    print({CLEAN: "RESULT: clean. This does not cover who may see whose data; the access tests do.",
           FINDING: "RESULT: BLOCKED, something was found.",
           NOT_RUN: "RESULT: BLOCKED, at least one check did not run."}[v])
    return v


def selftest():
    """Fake scanners, real git: a planted key, a risky line, a missing program and a silent scanner must all block."""
    planted = "FAKE" + "KEY-123"

    def fake(leak=None, sem=None, osv=(0, "{}", "")):
        def runner(cmd, cwd):
            if cmd[0] == "gitleaks":
                if leak is not None:
                    return leak
                text = deps_check.git(cwd, "diff", "--cached") if "--staged" in cmd else ""
                if planted in text:
                    path = next(a for a in cmd if a.startswith("--report-path=")).split("=", 1)[1]
                    Path(path).write_text(json.dumps([{"File": "app.py", "StartLine": 1, "RuleID": "generic",
                                                       "Secret": planted}]), encoding="utf-8")
                    return LEAK_CODE, "", ""
                return 0, "", ""
            if cmd[0] == "semgrep":
                if sem is not None:
                    return sem
                found = [p for p in Path(cwd).rglob("*.py")]
                hits = [{"path": p.name, "start": {"line": 1}, "check_id": "x.sql"} for p in found
                        if "SELECT '" in p.read_text(encoding="utf-8")]
                return (1 if hits else 0), json.dumps({"results": hits, "errors": [],
                                                       "paths": {"scanned": [p.name for p in found]}}), ""
            return osv
        return runner
    import datetime
    look = lambda eco, name: datetime.date(2020, 1, 1)
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        deps_check.git(root, "init", "-q")

        def state(text, runner, cfg=None, everything=False, extra=None):
            (root / "app.py").write_text(text, encoding="utf-8")
            for n, c in (extra or {}).items():
                (root / n).write_text(c, encoding="utf-8")
            deps_check.git(root, "add", "-A")
            return gate(root, everything, cfg=cfg, runner=runner, look=look)
        good = "x = 1\n"
        assert verdict(state(good, fake())) == CLEAN
        rows = state(f"k = '{planted}'\n", fake())
        assert verdict(rows) == FINDING and planted not in str(rows), "key found, value not shown"
        assert verdict(state("q = \"SELECT '\" + name\n", fake())) == FINDING
        risky = "q = \"SELECT '\" + name  # nosemgrep\n"
        assert verdict(state(risky, fake())) == FINDING, "a comment in the code approves nothing"
        assert verdict(state(risky, fake(), {"accepted": {"app.py": {"sql": "fixed text"}}})) == CLEAN
        assert verdict(state(risky, fake(), {"accepted": {"app.py": {"sql": " "}}})) == FINDING, "no reason, no pass"
        assert verdict(state(risky, fake(), {"accepted": {"app.py": {"other": "x"}, "b.py": {"sql": "x"}}})) == FINDING
        assert verdict(state(good, fake(leak=(1, "", "bad config")))) == NOT_RUN, "gitleaks code 1 is an error here"
        assert verdict(state(good, fake(sem=(2, "", "fatal")))) == NOT_RUN
        assert verdict(state(good, fake(sem=(0, "oops", "")))) == NOT_RUN
        silent = json.dumps({"results": [], "errors": [], "paths": {"scanned": []}})
        assert verdict(state(good, fake(sem=(0, silent, "")))) == NOT_RUN, "scanned nothing is not a pass"
        assert verdict(state(good, fake(osv=(1, "{}", "")))) == FINDING
        assert verdict(state(good, fake(osv=(127, "", "err")))) == NOT_RUN
        assert verdict(state(good, fake(osv=(128, "", "")))) == NOT_RUN
        assert verdict(state(good, fake(osv=(128, "", "")), {"no_dependencies": True})) == CLEAN

        def missing(cmd, cwd):
            return run(["no-such-scanner-" + cmd[0]], cwd)
        assert [s for _, s, _ in state(good, missing)][:3] == [NOT_RUN] * 3, "missing programs block"
        assert verdict(state(good, fake(), {"off": {"secrets": "no"}})) == CLEAN
        assert state(good, missing, {"off": {"secrets": "no"}})[0][1] == NOT_RUN, "secrets cannot be turned off"
        assert verdict(state(good, fake(sem=(2, "", "")), {"off": {"semgrep": "no code here"}})) == CLEAN
        assert verdict(state(good, fake(sem=(2, "", "")), {"off": {"semgrep": " "}})) == NOT_RUN
        unread = json.dumps({"results": [], "errors": [{"level": "warn", "path": "app.py", "message": "Syntax error"}],
                             "paths": {"scanned": ["app.py"]}})
        assert verdict(state(good, fake(sem=(0, unread, "")))) == NOT_RUN, "a file the scanner could not read"
        assert verdict(state(good, fake(sem=(0, unread, "")), {"accepted": {"*.py": {"not-read": "new syntax"}}})) == CLEAN
        vue = state(good, fake(sem=(1, json.dumps({"results": [{"path": "A.vue", "start": {"line": 1}, "check_id": "x.sql"}],
                                                   "errors": [], "paths": {"scanned": ["A.vue"]}}), "")), extra={"A.vue": "<p/>\n"})
        assert verdict(vue) == FINDING, "every staged file goes to the scanner"
        (root / "A.vue").unlink()
        # what is staged is what gets scanned, even when the file on disk was cleaned afterwards
        state("q = \"SELECT '\" + name\n", fake())
        (root / "app.py").write_text(good, encoding="utf-8")
        assert verdict(gate(root, runner=fake(), look=look)) == FINDING, "scans the staged version"
        assert verdict(state(good, fake(), {"no_dependencies": True}, extra={"requirements.txt": "widget-lib\n"})) == NOT_RUN
        assert verdict(state(good, fake())) == FINDING, "a new package without a yes stops"
        seen = []

        def osv_sees(cmd, cwd):
            if cmd[0] == "osv-scanner":
                seen.append((Path(cwd) / "requirements.txt").read_text(encoding="utf-8").strip())
            return fake()(cmd, cwd)
        (root / "requirements.txt").write_text("other\n", encoding="utf-8")
        gate(root, runner=osv_sees, look=look)
        assert seen == ["widget-lib"], "known holes are looked up for the staged version"
        (root / "requirements.txt").write_text("widget-lib\n", encoding="utf-8")
        assert verdict(gate(root, True, runner=fake(), look=look)) == FINDING, "no base: every package is compared"
        yes = {"approved_dependencies": ["widget-lib"]}
        assert verdict(state(good, fake(), yes)) == CLEAN
        deps_check.git(root, "-c", "user.name=t", "-c", "user.email=t", "commit", "-q", "--no-verify", "-m", "one")
        assert verdict(gate(root, cfg=yes, runner=fake(), look=look)) == NOT_RUN, "nothing staged is not a pass"
        assert verdict(gate(root, cfg=yes, runner=fake(), look=look, hook=True)) == CLEAN, "a commit that only changes its message"
        state(f"k = '{planted}'\n", fake())
        assert verdict(gate(root, True, cfg=yes, runner=fake(), look=look)) == FINDING, "--all also reads what is not saved yet"
        assert main(["--al"]) == NOT_RUN, "a mistyped option is not ignored"
    print("selftest OK: planted key, risky line, missing program, crash, silent scanner and unapproved package all "
          "block; clean passes; no secret value printed")


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        selftest()
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    try:
        deps_check.only(argv, {"--base", "--root", "--config"}, {"--all", "--hook"})
        root = Path(opt("--root", "."))
        top = Path(deps_check.git(root, "rev-parse", "--show-toplevel").strip())
        cfg_file = Path(opt("--config", top / "scan-gate.json"))
        if not cfg_file.is_file():
            raise RuntimeError(f"settings file {cfg_file.name} is missing")
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        rows = gate(root, "--all" in argv, opt("--base", None), cfg, hook="--hook" in argv)
    except Exception as e:
        print(f"[DID NOT RUN] {e}\n    {NOT_RUN_PLAIN}\nRESULT: BLOCKED, the gate itself did not run.")
        return NOT_RUN
    return report(rows)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
