---
name: paper-search
description: "Find the passages that answer a question across all ingested papers, each with its page citation."
argument-hint: "<text folder> 'question words' [--top 8]"
disable-model-invocation: true
---

Run this read-only check from research-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/paper_search.py" $ARGUMENTS
```
If `${CLAUDE_PLUGIN_ROOT}` above is still written as a variable (some AI tools do not fill it in), the plugin root
is two folders up from this SKILL.md file: the script is `../install/kit/scripts/paper_search.py` next to this skill's
folder. Use that absolute path instead.

Run two or three phrasings with the words a paper would use (it ranks by keywords). Answer only from the passages returned, cite each as file#^p<page>-<n>, and mark any passage flagged OCR as needing a check against the page image.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
