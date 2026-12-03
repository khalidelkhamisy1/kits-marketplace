---
name: check-workflow
description: "Dry-run a workflow script against stub agents, without spending tokens."
argument-hint: "<workflow.js> '<args json>'"
disable-model-invocation: true
---

Run this read-only check from graph-workflow-kit, then tell the user what it found, in their language:

```
node "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/check_workflow.js" $ARGUMENTS
```
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/check_workflow.js` next to this skill's
folder. Use that absolute path instead.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
