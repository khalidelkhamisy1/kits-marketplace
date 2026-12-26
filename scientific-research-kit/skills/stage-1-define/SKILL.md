---
name: stage-1-define
description: Stage 1 of a research project - who the researcher is, what the study is, its limits, and which stages it needs. Use when a project has just been made or define.md is not closed.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** the researcher. **Out:** `1-define/define.md`.

1. Open `1-define/define.md`. Every line has the form `Name: value`. Keep the names as they are.
2. Ask the researcher for the empty lines, at most four questions in one message. Explain each in one plain sentence.
3. Write what they say. Never fill a line by guessing. "I do not know" is written `not known yet`; Field, Study type, Output, Ethics status and Stages needed cannot stay unknown.
4. Ask these three questions and write the answers under "Before we start":
   - Which parts will an AI tool do, and which will you do yourself?
   - Where do the papers and the data come from, and do the data stand for the people or animals you want to speak about?
   - Are names and other identities taken out of the data? If not, the data do not enter this project.
5. Suggest the stages from the output, and let the researcher choose:
   - review article: 1, 2, 5, 7, 8
   - research paper, study not started: 1 to 8
   - research paper, data already collected: 1 to 8. In stage 3 write the design as it was done. In stage 6 write in the plan that the data existed before it.
   - thesis chapter of theory: 1, 5, 7
   Write them as single numbers with commas (`1, 2, 3`), never `1-8` or "all".
6. Show the whole file. Ask: "Is every line right?" Write the researcher's name after `Confirmed by:` only after they say yes.

Ethics status is `approved` with the number, `submitted`, or `not needed` with the reason. If animals, patients, samples or records are used and there is no approval, say plainly that the work waits for it.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 1`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
