---
name: stage-2-question
description: Stage 2 of a research project - find one research question worth answering and compare it with the nearest published papers. Use for choosing a research point, a gap, or a thesis topic.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** `1-define/define.md`. **Out:** `2-question/question.md`, `2-question/nearest.csv`, `2-question/novelty.md`, `2-question/judge.md`, lines in `5-evidence/search-log.csv`.

1. Ask what the researcher already has in mind. If nothing: ask for one good paper they liked, and read its limits and "future work" sentences.
2. Offer at most three questions that fit the budget and the equipment in `define.md`. For each: what a yes and a no would each change. The researcher picks.
3. Write the pick in `question.md` with its parts: population or model, intervention or exposure, comparison, outcome.
4. Run at least three searches with different words, each one: `python "${CLAUDE_PLUGIN_ROOT}/scripts/find_papers.py" search 5-evidence "words"`
   Use the other names of the drug, the disease and the test. The program asks three databases and keeps the log.
5. Open `5-evidence/papers.csv`. For EVERY paper in it, read the title. For every near one, read the abstract. Papers marked RETRACTED are out.
6. Fill `nearest.csv` with at least five papers, the most alike first. Under population, intervention, comparison, outcome and method write one word against our question: `same`, `close` (a like dose, a sister drug, a related test) or `different`. When unsure between two, take the more alike. "Different" names a fact (another dose, organ, model, time, measurement), not "our study is newer".
7. A map of citing papers (Connected Papers, Litmaps, Research Rabbit) finds what words miss. Give the researcher the best paper's DOI and ask them to paste back anything near.
8. If a paper already answers the question, say so at once and go back to step 2.
9. Start the agent `judge` with: stage 2, this folder. It writes `judge.md`. Show the researcher each point, one at a time. THEY answer; write their words after `ANSWER n:` on the same line. You may explain a point, never answer it.
10. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/novelty.py" .` It gives a novelty percentage from the marks. Tell the researcher the number together with the nearest paper and the sentence under the table. Never give a number of your own. Never change a mark to raise it. If the judge or the researcher corrects a mark, run it again.
11. The question is shown to the supervisor or a specialist before money is spent. Write who and when after `Shown to:`.

Never write "first", "never studied" or "novel". Write: not found in the searches of <date>. A search cannot prove that nothing exists.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 2`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
