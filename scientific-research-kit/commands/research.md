---
description: Work on a research project - shows where it stands and opens the right stage (1 define, 2 question, 3 design, 4 assays, 5 evidence, 6 results, 7 writing, 8 submission).
argument-hint: [stage number]
---

1. If this folder and its parents have no `research-kit.json`, there is no project yet. Ask for a short project name and the folder to put it in, then run:
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/new_project.py" "<folder>/<name>"`
   Tell the researcher to open a new session in that folder and type `/research`. Stop.
2. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --status`
3. Tell the researcher, in their language and in at most three sentences: what is closed, what changed, what is next.
4. Stage to open: `$ARGUMENTS` if it is a number, otherwise the one the program names as next. Open the skill of that stage and follow it:
   1 `stage-1-define`, 2 `stage-2-question`, 3 `stage-3-design`, 4 `stage-4-assays`, 5 `stage-5-evidence`, 6 `stage-6-results`, 7 `stage-7-writing`, 8 `stage-8-submit`.
5. If the researcher asks "is my idea new?", the answer is the percentage of stage 2 with its nearest paper, not an opinion.
6. A stage marked `changed`: run `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage N` first. PASS closes it again.
