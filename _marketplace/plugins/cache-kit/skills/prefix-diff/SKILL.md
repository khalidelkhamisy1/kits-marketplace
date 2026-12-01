---
name: prefix-diff
description: "Find the exact character where two prompts stop sharing a cacheable prefix."
argument-hint: "<a.txt> <b.txt>"
disable-model-invocation: true
---

Run this read-only check from cache-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/prefix_diff.py" $ARGUMENTS
```

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
