---
name: verify-quotes
description: "Check every evidence-card quote appears verbatim in its source file."
argument-hint: "<cards.txt> <sources dir>"
disable-model-invocation: true
---

Run this read-only check from agent-pipeline-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/verify_quotes.py" $ARGUMENTS
```

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
