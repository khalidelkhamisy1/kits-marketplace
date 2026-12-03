---
name: session-cost
description: "What your Claude Code sessions cost at API list price: by model, by job, and on a cheaper model team."
argument-hint: "[logs dir] [--cheap model] [--mid model] [--since YYYY-MM-DD]"
disable-model-invocation: true
---

Run this read-only check from cost-control-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/log_audit.py" --prices "${CLAUDE_PLUGIN_ROOT}/data/claude-prices.json" $ARGUMENTS
```
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/log_audit.py` next to this skill's
folder, and the data file is `../../data/`. Use that absolute path instead.

Defaults when the user gives none: logs dir = the current project's folder under ~/.claude/projects (expand ~; the folder name is the project path with every non-letter-or-digit replaced by '-'), or ~/.claude/projects for all projects if they ask for everything; --cheap claude-haiku-5-5 --mid claude-sonnet-5-5. Tell the user the prices were checked on the `_checked` date in the prices file and are API list prices: on a Pro/Max/Team plan this is what the same work would cost on the API, not what they paid.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
