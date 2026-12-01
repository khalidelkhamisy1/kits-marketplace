---
name: diff-scope
description: "Flag changed files outside the plan and lines changed only in whitespace."
argument-hint: "[--allow <path> ...]"
disable-model-invocation: true
---

Run this read-only check from karpathy-coding-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/diff_scope.py" $ARGUMENTS
```

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
