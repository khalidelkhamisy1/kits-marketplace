---
name: scan-gate
description: "Scan staged files (or the whole project) for secrets, risky code and bad packages. A check that did not run is a failure."
argument-hint: "[--all] [--base <ref>]"
disable-model-invocation: true
---

Run this read-only check from security-audit-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/scan_gate.py" $ARGUMENTS
```
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/scan_gate.py` next to this skill's
folder. Use that absolute path instead.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
