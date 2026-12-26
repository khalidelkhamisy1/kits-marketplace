#!/usr/bin/env python3
"""new_project.py - make an empty research project from the kit's template.

Usage:  python new_project.py "<folder>"        python new_project.py --selftest
Never writes into a folder that already holds something.
"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitlib import utf8

TEMPLATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "template")


def make(folder):
    if os.path.exists(folder) and (not os.path.isdir(folder) or os.listdir(folder)):
        raise ValueError("the folder already holds something; choose a new name")
    shutil.copytree(TEMPLATE, folder, dirs_exist_ok=True)
    for d in ("5-evidence/pdf", "5-evidence/text", "6-results/figures"):
        os.makedirs(os.path.join(folder, d), exist_ok=True)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "my study"); make(p)
        assert os.path.exists(os.path.join(p, ".claude", "settings.json")) and os.path.isdir(os.path.join(p, "5-evidence", "pdf"))
        try:
            make(p); raise SystemExit("wrote over a project")
        except ValueError:
            pass
    print("new_project selftest ok")
    return 0


def main(argv):
    utf8()
    if "--selftest" in argv:
        return selftest()
    if len(argv) != 1:
        print(__doc__); return 2
    try:
        make(argv[0])
    except (ValueError, OSError) as e:
        print(f"not made: {e}"); return 1
    print(f"made {os.path.abspath(argv[0])}. Open a new session in that folder and type /research")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
