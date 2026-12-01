"""Leak gate for this repo: run before every commit (git hook) and on every push (GitHub check).

Blocks the commit when:
  1. a changed kit has a leak: a private term from agnostic-terms.txt (local only, never committed),
     a machine path, an e-mail, or non-English text (agnostic_check.py);
  2. any changed file holds something that looks like a secret (API key, token, private key);
  3. a changed script's --selftest fails;
  4. _marketplace/ is out of date with the kits (it rebuilds it; you review, git add, commit again).

Usage:  python _tools/leak_gate.py            # staged changes (the pre-commit hook runs this)
        python _tools/leak_gate.py --all      # every tracked file (CI, or a full check by hand)
        python _tools/leak_gate.py --selftest
Install the hook once per clone:  git config core.hooksPath .githooks
Skipping it (git commit --no-verify) skips the protection; the GitHub check still runs on push.
Stdlib only.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agnostic_check  # noqa: E402

SECRETS = re.compile(
    r"sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
    r"|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
GENERATED = ("_marketplace/", ".claude-plugin/marketplace.json", "README.md")
SELFTEST_FLAG = {"verify_quotes.py": "--demo"}


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def changed_files(root: Path, everything: bool) -> list[str]:
    out = git(root, "ls-files") if everything else git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
    return [f for f in out.splitlines() if f]


def kit_of(path: str) -> str | None:
    top = path.split("/", 1)[0]
    return top if top.endswith("-kit") else None


def selftest_targets(files: list[str]) -> list[str]:
    return [f for f in files if f.endswith(".py") and (re.fullmatch(r"[\w-]+-kit/scripts/[\w-]+\.py", f)
                                                     or re.fullmatch(r"_tools/[\w-]+\.py", f))
            and not f.endswith("leak_gate.py")]


def run(root: Path, everything: bool) -> list[str]:
    files = changed_files(root, everything)
    problems = []
    terms_file = root / "_tools" / "agnostic-terms.txt"
    terms = agnostic_check.load_terms(terms_file)
    if not terms:
        print("note: no _tools/agnostic-terms.txt here, so private project names are not checked "
              "(paths, e-mails, secrets and selftests still are)")

    for kit in sorted({k for f in files if (k := kit_of(f))}):
        if (root / kit).is_dir():
            problems += [f"{kit}/{hit}" for hit in agnostic_check.check(root / kit, terms)]

    for f in files:
        p = root / f
        if f.startswith("_marketplace/") or not p.is_file() or p.suffix.lower() not in agnostic_check.TEXT | {""}:
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if m := SECRETS.search(line):
                problems.append(f"{f}:{n}: [secret] {m.group(0)[:12]}... looks like a key or token")

    for f in selftest_targets(files):
        flag = SELFTEST_FLAG.get(Path(f).name, "--selftest")
        r = subprocess.run([sys.executable, str(root / f), flag], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=root, timeout=120)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
            problems.append(f"{f}: {flag} failed (exit {r.returncode}): " + " | ".join(tail))

    builder = root / "_tools" / "build_plugins.py"
    if builder.exists() and any(kit_of(f) or f.startswith("_tools/") for f in files):
        r = subprocess.run([sys.executable, str(builder)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=root)
        if r.returncode != 0:
            problems.append(f"build_plugins.py failed: {(r.stdout + r.stderr).strip()[-300:]}")
        else:
            stale = git(root, "status", "--porcelain", "--", *GENERATED) if everything else \
                git(root, "diff", "--name-only", "--", *GENERATED)
            if stale.strip():
                problems.append("_marketplace/ was out of date with the kits. It is rebuilt now: review it, "
                                "`git add -A`, and commit again.")
    return problems


def selftest() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, "init", "-q")
        (root / "_tools").mkdir()
        for name in ("agnostic_check.py", "leak_gate.py"):
            (root / "_tools" / name).write_text((ROOT / "_tools" / name).read_text(encoding="utf-8"), encoding="utf-8")
        kit = root / "widget-kit"
        (kit / "scripts").mkdir(parents=True)
        (kit / "README.md").write_text("Generic kit for Acme.\n", encoding="utf-8")
        (kit / "scripts" / "ok.py").write_text("import sys; sys.exit(0)\n", encoding="utf-8")
        git(root, "add", "-A")
        assert run(root, False) == [], run(root, False)

        (kit / "README.md").write_text("Built for Secret Client. Mail me@corp.io\n", encoding="utf-8")
        (root / "_tools" / "agnostic-terms.txt").write_text("secret client\n", encoding="utf-8")
        (root / "_tools" / "notes.txt").write_text("key = sk-ant-" + "a" * 30 + "\n", encoding="utf-8")
        (kit / "scripts" / "bad.py").write_text("import sys; sys.exit(3)\n", encoding="utf-8")
        git(root, "add", "-A")
        found = " ".join(run(root, False))
        for kind in ("[term]", "[email]", "[secret]", "bad.py: --selftest failed"):
            assert kind in found, (kind, found)
        assert run(root, True), "--all mode finds the same leaks"
    print("selftest OK: clean passes; private term, e-mail, secret and failing selftest block")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles default to a code page without Arabic
        stream.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in sys.argv:
        selftest()
        return 0
    try:
        problems = run(ROOT, "--all" in sys.argv)
    except Exception as e:  # a security gate fails closed, but says why
        print(f"leak_gate could not run: {e!r}\nFix it, or commit with --no-verify if you are sure.")
        return 1
    if problems:
        print("COMMIT BLOCKED / الـ commit اتوقف:")
        print("\n".join(f"  {i}. {p}" for i, p in enumerate(problems, 1)))
        return 1
    print("leak_gate: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
