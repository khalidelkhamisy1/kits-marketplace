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
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/skill_overlap.py` next to this skill's
folder. Use that absolute path instead.

With no arguments, pass ~/.claude/skills and --plugins ~/.claude/plugins/installed_plugins.json (expand ~ to the real home folder).

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
