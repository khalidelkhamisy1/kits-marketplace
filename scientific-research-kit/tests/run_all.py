#!/usr/bin/env python3
"""Runs every self-test of the kit and the sample project, side by side. Exit 0 when all pass.
Usage: python tests/run_all.py        A test that needs a library you do not have says "skipped"."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def one(cmd):
    try:
        r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        return cmd, r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return cmd, 1, "took too long"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    S = os.path.join(KIT, "scripts")
    jobs = [[os.path.join(S, f), "--selftest"] for f in sorted(os.listdir(S)) if f.endswith(".py") and f != "kitlib.py"] + [[os.path.join(KIT, "hooks", "first_time.py"), "--selftest"], [os.path.join(KIT, "tests", "sample_project.py")]]
    bad = 0
    with ThreadPoolExecutor(3) as pool:
        for cmd, code, text in pool.map(one, jobs):
            bad += code != 0; last = text if code or "sample" in cmd[0] else text.splitlines()[-1] if text else ""
            print(("ok     " if not code else "FAILED ") + os.path.basename(cmd[0]) + "\n         " + last.replace("\n", "\n         "))
    print("\nall passed" if not bad else f"\n{bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
