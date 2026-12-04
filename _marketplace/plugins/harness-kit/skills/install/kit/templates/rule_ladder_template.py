"""Rule ladder audit (PRINCIPLES 23): where does each hard rule in the rules file actually live?

permission = a deny/ask rule in the tool's settings names it; hook = a hook or guard script names it;
instructions = only the rules file says it (the model can ignore it under load). Instruction-only rules
are the candidates to move down a rung. Reports only; never edits; always exits 0.
TEMPLATE: copy to harness/rule_ladder.py and fill CONFIG.
Usage: python rule_ladder.py [--all]  |  --selftest
"""
import json
import os
import re
import sys
import tempfile

ROOT = os.environ.get("PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_FILE = "{{RULES_FILE}}"            # e.g. CLAUDE.md
SETTINGS_FILES = []                      # TEMPLATE: set to {{SETTINGS_FILES}}, e.g. [".claude/settings.json"]
HOOK_SOURCES = []                        # TEMPLATE: set to {{HOOK_SOURCES}}, e.g. ["harness/guard.py", "harness/hook.py"]

HARD = re.compile(r"\b(never|always|must|only|deny|denies|denied|forbidden|protected|no)\b", re.I)
TOKEN = re.compile(r"`([^`]{3,80})`")    # backtick terms are the checkable names (paths, commands, files)


def read(path):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def permission_text():
    out = []
    for s in SETTINGS_FILES:
        try:
            perms = json.loads(read(s) or "{}").get("permissions", {})
        except ValueError:
            continue
        out += [r for k in ("deny", "ask") for r in perms.get(k, [])]
    return "\n".join(out)


def rung(tokens, perms, hooks):
    norm = lambda t: t.strip("/ ").lower()
    # ponytail: substring match - a name in a hook proves it is mentioned, not enforced; read the hook to confirm
    if any(norm(t) and norm(t) in perms.lower() for t in tokens):
        return "permission"
    if any(norm(t) and norm(t) in hooks.lower() for t in tokens):
        return "hook"
    return "instructions"


def audit():
    perms, hooks = permission_text(), "\n".join(read(h) for h in HOOK_SOURCES)
    rows = []
    for n, line in enumerate(read(RULES_FILE).splitlines(), 1):
        if not HARD.search(line):
            continue
        tokens = TOKEN.findall(line)
        rows.append((n, rung(tokens, perms, hooks) if tokens else "instructions", line.strip()[:110]))
    return rows


def report(rows, show_all):
    counts = {k: sum(r[1] == k for r in rows) for k in ("permission", "hook", "instructions")}
    print(f"Rule ladder over {RULES_FILE}: {len(rows)} hard lines | " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for n, where, text in rows:
        if show_all or where == "instructions":
            print(f"  L{n:<4} {where:<12} {text}")
    print("Move one instruction-only rule down a rung per failure it caused (hook, or permission if it can be a wall).")


def selftest():
    global ROOT, RULES_FILE, SETTINGS_FILES, HOOK_SOURCES
    with tempfile.TemporaryDirectory() as d:
        ROOT, RULES_FILE, SETTINGS_FILES, HOOK_SOURCES = d, "rules.md", ["s.json"], ["guard.py"]
        open(os.path.join(d, "rules.md"), "w").write(
            "Never edit `final/` files.\nNever run `drop table`.\nAlways be polite.\nA plain line.\n")
        open(os.path.join(d, "s.json"), "w").write('{"permissions": {"deny": ["Edit(/final/**)"]}}')
        open(os.path.join(d, "guard.py"), "w").write('BLOCK = ["drop table"]\n')
        rows = audit()
        assert [r[1] for r in rows] == ["permission", "hook", "instructions"], rows
        open(os.path.join(d, "s.json"), "w").write("not json")
        assert audit()[0][1] == "instructions"
    print("rule_ladder selftest: PASS")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    try:
        report(audit(), "--all" in sys.argv)
    except Exception as e:  # an audit crash never blocks the session
        print(f"rule ladder failed: {e!r}", file=sys.stderr)
    sys.exit(0)
