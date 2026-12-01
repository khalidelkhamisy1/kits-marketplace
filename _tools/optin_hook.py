"""Opt-in gate for a kit guard shipped as a plugin hook. Copied into each plugin's hooks/ by build_plugins.py.

A guard runs only in projects that list it in <project>/.claude/kit-guards.json, e.g. {"workflow-guard": true}.
Everywhere else this exits 0 with no output (no decision). A crash or timeout never blocks the session.

Usage (from hooks.json): python optin_hook.py <guard-name> <guard script path>  < hook event JSON
       python optin_hook.py --selftest
"""
import json
import os
import subprocess
import sys
from pathlib import Path


def enabled(guard: str, event: dict) -> bool:
    root = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    cfg = Path(root) / ".claude" / "kit-guards.json"
    try:
        return json.loads(cfg.read_text(encoding="utf-8")).get(guard) is True
    except (OSError, ValueError, AttributeError):
        return False


def main(argv: list[str]) -> int:
    guard, script = argv[1], argv[2]
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except ValueError:
        event = {}
    if not enabled(guard, event):
        return 0
    try:
        r = subprocess.run([sys.executable, script], input=raw, capture_output=True, text=True,
                           encoding="utf-8", timeout=12)
    except Exception as e:  # never block on our own failure
        print(f"kit guard {guard} failed to run: {e}", file=sys.stderr)
        return 0
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    return r.returncode if r.returncode in (0, 2) else 0


def selftest() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        guard = Path(tmp) / "g.py"
        guard.write_text("import sys; sys.stdin.read(); print('DENY', file=sys.stderr); sys.exit(2)\n", encoding="utf-8")
        event = json.dumps({"cwd": tmp, "tool_name": "Agent"})
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

        def run():
            return subprocess.run([sys.executable, __file__, "g", str(guard)], input=event, capture_output=True,
                                  text=True, env=env).returncode
        assert run() == 0, "off by default"
        (Path(tmp) / ".claude").mkdir()
        (Path(tmp) / ".claude" / "kit-guards.json").write_text('{"g": true}', encoding="utf-8")
        assert run() == 2, "on when listed"
        (Path(tmp) / ".claude" / "kit-guards.json").write_text("{broken", encoding="utf-8")
        assert run() == 0, "bad config = off"
        guard.write_text("raise SystemExit(1)\n", encoding="utf-8")
        (Path(tmp) / ".claude" / "kit-guards.json").write_text('{"g": true}', encoding="utf-8")
        assert run() == 0, "guard crash never blocks"
    print("selftest OK: off by default, on when listed, bad config off, crash never blocks")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    try:
        sys.exit(main(sys.argv))
    except Exception:
        sys.exit(0)
