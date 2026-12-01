---
name: team-check
description: "Format check for a team job folder: brief, research, draft, review, final."
argument-hint: "<job folder>"
disable-model-invocation: true
---

Run this read-only check from agent-team-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/team_check.py" $ARGUMENTS
```

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
