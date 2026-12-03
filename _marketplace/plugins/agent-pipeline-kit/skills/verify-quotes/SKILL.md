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
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/verify_quotes.py` next to this skill's
folder. Use that absolute path instead.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
