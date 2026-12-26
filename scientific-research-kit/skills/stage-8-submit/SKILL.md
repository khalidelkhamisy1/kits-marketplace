---
name: stage-8-submit
description: Stage 8 of a research project - journal choice, checklist, cover letter, AI disclosure and preparation for reviewers or a thesis defence. Use before submission or a defence.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** the closed paper. **Out:** `8-submit/journal.md`, `checklist.csv`, `cover-letter.md`, `disclosure.md`, `questions.md`.

1. Journal. Offer three whose recent papers in `papers.csv` are near this one. The researcher picks. Before paying any fee they check: is it listed in PubMed, Scopus or DOAJ on that site itself, who are the editors, what does it cost.
2. Open the journal's own "Instructions for authors" page today. Write the date, the word limit and its rule on AI tools in `journal.md`. If the page does not open, ask the researcher to paste it. Never write a journal's rule from memory.
3. `checklist.csv`: `item, state, where or why`. Add EVERY demand of that page to the lines already there. State is `done` or `not needed`, with the place in the paper or the reason.
4. The right reporting list is on it: ARRIVE for animals, CONSORT for trials, PRISMA for systematic reviews, STROBE for observational studies.
5. `disclosure.md`: read `logs/ai-use.csv`. Name every tool, what it did, and that the authors checked and answer for all of it. Use the journal's own form of words if it gives one. A tool is never an author. Hiding the use is the offence, not the use.
6. `cover-letter.md`: the question, the main result with its number, why this journal, that it is not under review elsewhere. No "novel" and no "first".
7. `questions.md`: ten hard questions a reviewer or examiner would ask, half of them on the weakest points in `review.md` and the `judge.md` files. Ask the researcher one at a time. Write THEIR answer after `Answer:`, then say what is missing in it.
8. The researcher submits. You never send, upload or accept terms for them.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 8`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
