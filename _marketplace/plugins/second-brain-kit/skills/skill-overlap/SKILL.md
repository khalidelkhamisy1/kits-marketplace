---
name: skill-overlap
description: "List skill pairs that claim the same job, so one can be merged into the other."
argument-hint: "[SKILLS_DIR ...]"
disable-model-invocation: true
---

Run this read-only check from second-brain-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/skill_overlap.py" $ARGUMENTS
```

With no arguments, pass ~/.claude/skills and --plugins ~/.claude/plugins/installed_plugins.json (expand ~ to the real home folder).

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
