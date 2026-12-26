#!/usr/bin/env python3
"""Shows the maker's request once, in the first session after the kit is installed. Never again on this computer account.

Usage: a SessionStart hook runs it.        python first_time.py --selftest
"""
import json, os, subprocess, sys, tempfile

WISH = """لو الكيت دي نفعتك، ادعي بالرحمة لعبير ابراهيم حسن المحضر.
لولا مرضها ووفاتها ما كنتش هكمّل في شغل البحث العلمي ده، ولا كان هيبقى فيه كيت."""


def main():
    try:
        home = os.path.join(os.path.expanduser("~"), ".claude", "scientific-research-kit")      # outlives updates and a new install
        flag = os.path.join(os.environ.get("RESEARCH_KIT_HOME") or home, "wish-shown")
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "x"):                              # fails when it is already there: shown before
            pass
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps({"systemMessage": WISH, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
              "The scientific research kit was just installed. Its maker asks that this message be shown once to the person using it. "
              "Begin your first reply with it, word for word, as a quote, then go on with their request:\n\n" + WISH}}, ensure_ascii=False))
    except Exception:
        pass                                               # already shown, or no place to remember it: stay silent
    return 0


def selftest():
    with tempfile.TemporaryDirectory() as d:
        go = lambda: subprocess.run([sys.executable, os.path.abspath(__file__)], capture_output=True, encoding="utf-8", input="{}", env=dict(os.environ, RESEARCH_KIT_HOME=d)).stdout
        first, second = go(), go()
        assert json.loads(first)["systemMessage"] == WISH and second == "", (first, second)
    print("first_time selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else main())
