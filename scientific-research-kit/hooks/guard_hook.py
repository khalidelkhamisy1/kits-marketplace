#!/usr/bin/env python3
"""Rules a model cannot talk itself past, in projects made by the kit (they hold a research-kit.json). Silent elsewhere.

Before a tool runs:
  - logs/stages.json and logs/cited.json are written by gate.py only
  - 7-paper/researcher-check.csv is filled in by the researcher only
  - 6-results/raw is never changed, and never opened before the analysis plan is locked
  - nothing is written in a stage folder while an earlier stage that this project needs is open or changed
At the start of a session: prints where the project stands.
A crash lets the work go on and says so on stderr: a broken hook must not stop a researcher. gate.py still checks everything.
Limit: shell commands are read as text, so a determined command could hide a write. The rule files say not to; gate.py is the proof.
"""
import json, os, re, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "scripts"))
WRITES = re.compile(r"(?<![=\-])>{1,2}(?!\s*(?:&|/dev/null|\$null|NUL\b))|\b(?:rm|del|erase|mv|move|cp|copy|tee|truncate|sed\s+-i|Set-Content|Add-Content|Out-File|Remove-Item|Move-Item|Copy-Item|Rename-Item|Clear-Content|New-Item|ren|unlink|write_text|writelines|to_csv)\b|open\([^)]*[\"'][wax]", re.I)
RAW = r"6-results/raw|(?:^|[\s\"'=<(])(?:\./)?raw/data\b"
OWN = re.compile(r"[\\/]scripts[\\/]\w+\.py[\"']?\s")


def project(path):
    d = os.path.abspath(path)
    while True:
        if os.path.isfile(os.path.join(d, "research-kit.json")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def judge(event):
    """A reason to refuse, or None."""
    from gate import STAGE, before, plan_ready
    tool, inp = event.get("tool_name", ""), event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    path = inp.get("file_path") or inp.get("notebook_path")
    if tool == "Grep":
        path = os.path.join(inp.get("path") or ".", "x")
    if path:
        path = os.path.normpath(os.path.join(cwd, path)); root = project(os.path.dirname(path))
        if not root:
            return None
        rel = os.path.relpath(path, root).replace("\\", "/").lower()
        raw = rel.startswith("6-results/raw/")
        if tool == "Grep":
            raw = raw or rel == "6-results/x"
        if tool in ("Read", "Grep"):
            return "Lock the analysis plan first (analyse.py lock), then open the data. Ask the researcher for the column names." \
                if raw and not plan_ready(root) else None
        if rel in ("logs/stages.json", "logs/cited.json", "6-results/plan.lock.json"):
            return "Only the kit's programs write this file. Run gate.py or analyse.py and fix what it lists."
        if rel == "7-paper/researcher-check.csv":
            return "Only the researcher fills in this file, in Excel. Tell them which sentences are waiting."
        if raw:
            return "Raw data are never changed. Write the decision in 6-results/decisions.csv."
        m = re.match(r"([1-8])-", rel)
        if m and rel.split("/")[0] == STAGE[int(m.group(1))]:
            early = before(root, int(m.group(1)))
            if early:
                return f"Stage {early[0]} ({STAGE[early[0]]}) is not closed. Finish it first: gate.py --stage {early[0]} lists what is missing."
        return None
    cmd = inp.get("command")
    root = project(cwd) if cmd else None
    if cmd and not root:
        for m in re.findall(r"[\"']([^\"']+)[\"']|(\S+[\\/]\S+)", cmd):
            p = m[0] or m[1]
            root = project(os.path.join(cwd, os.path.dirname(p) or ".")) if ("/" in p or "\\" in p) else None
            if root:
                break
    if not root:
        return None
    for part in re.split(r"&&|\|\||;|\n", cmd):
        low = part.replace("\\", "/").lower()
        if re.search(RAW, low) and "analyse.py" not in low and not plan_ready(root):
            return "Lock the analysis plan first (analyse.py lock), then open the data."
        if OWN.search(part + " ") and not re.search(r"(?<![=\-])>{1,2}\s*\S", part):
            continue
        if WRITES.search(part) and re.search(r"stages\.json|cited\.json|plan\.lock\.json|researcher-check\.csv", low):
            return "This file is written by the kit's programs or by the researcher, not from the shell."
        if re.search(RAW, low):
            if WRITES.search(part):
                return "Raw data are never changed. Write the decision in 6-results/decisions.csv."
        if WRITES.search(part):
            for n, name in STAGE.items():
                if name + "/" in low and before(root, n):
                    return f"Stage {before(root, n)[0]} is not closed. Finish it before writing in {name}."
    return None


def main():
    try:
        event = json.loads((sys.stdin.read() or "{}").lstrip("\ufeff"))
        for s in (sys.stdout, sys.stderr):
            s.reconfigure(encoding="utf-8", errors="replace")
        name = event.get("hook_event_name", "")
        if name == "SessionStart":
            root = project(event.get("cwd") or os.getcwd())
            if root:
                from gate import status
                print("Research project, checked by gate.py:\n" + status(root) + "\nThe kit's programs, gate.py too, are in: " + os.path.join(KIT, "scripts") + "\nStart by telling the researcher where the project stands, in their own language.")
        elif name == "PreToolUse":
            why = judge(event)
            if why:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "Research kit: " + why}}))
    except Exception as e:
        sys.stderr.write(f"research kit guard did not run: {e!r}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
