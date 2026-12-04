"""PreCompact hook: write the current plan to a file right before the context is compressed (PRINCIPLES 24).

TEMPLATE: copy to harness/precompact_save.py, fill CONFIG, wire it to the tool's pre-compaction event
(templates/hooks/claude-code.json "PreCompact"), and have the session brief print SAVE_FILE after a compaction.
A crash or a missing file never blocks: the hook always exits 0.
Usage: python precompact_save.py  (hook input JSON on stdin, ignored)  |  --selftest
"""
import glob
import os
import sys
import tempfile
import time

ROOT = os.environ.get("PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN_FILE = "{{PLAN_FILE}}"          # steps file; its first unchecked box "- [ ]" is the current step
SAVE_FILE = "{{SAVE_FILE}}"          # e.g. harness/state/precompact.md
# (label, glob relative to ROOT, "head" or "tail", lines): newest match of each glob is copied in
SOURCES = []                         # TEMPLATE: set to {{SAVE_SOURCES}}, e.g. [("Latest decision", "memory/decisions/*.md", "head", 20)]


def current_step(root):
    try:
        with open(os.path.join(root, PLAN_FILE), encoding="utf-8") as f:
            return next((ln.strip() for ln in f if ln.lstrip().startswith("- [ ]")), "none open")
    except OSError:
        return "plan file not found"


def newest(root, pattern):
    files = [p for p in glob.glob(os.path.join(root, pattern), recursive=True) if os.path.isfile(p)]
    return max(files, key=os.path.getmtime) if files else None


def build(root):
    out = [f"# Compaction save {time.strftime('%Y-%m-%d %H:%M')}", "", f"Current step: {current_step(root)}"]
    for label, pattern, end, n in SOURCES:
        p = newest(root, pattern)
        if not p:
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            continue
        part = lines[:n] if end == "head" else lines[-n:]
        out += ["", f"## {label}: {os.path.relpath(p, root)}", *part]
    return "\n".join(out) + "\n"


def save(root):
    dest = os.path.join(root, SAVE_FILE)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest + ".tmp", "w", encoding="utf-8") as f:
        f.write(build(root))
    os.replace(dest + ".tmp", dest)  # a hook killed mid-write never leaves a truncated save
    return dest


def selftest():
    global PLAN_FILE, SAVE_FILE, SOURCES
    PLAN_FILE, SAVE_FILE = "steps.md", "state/save.md"
    SOURCES = [("Log", "logs/*.md", "tail", 1), ("Missing", "none/*.md", "head", 5)]
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "steps.md"), "w").write("- [x] one\n- [ ] two: build widget\n- [ ] three\n")
        os.makedirs(os.path.join(d, "logs"))
        open(os.path.join(d, "logs", "a.md"), "w").write("old\nlast line\n")
        text = open(save(d), encoding="utf-8").read()
        assert "Current step: - [ ] two: build widget" in text, text
        assert "## Log: " in text and text.rstrip().endswith("last line"), text
        assert "Missing" not in text
        assert current_step(os.path.join(d, "nowhere")) == "plan file not found"
    print("precompact selftest: PASS")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    try:
        sys.stdin.read() if not sys.stdin.isatty() else None
        save(ROOT)
    except Exception as e:  # never block compaction
        print(f"precompact save failed: {e!r}", file=sys.stderr)
    sys.exit(0)
