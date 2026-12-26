---
name: stage-7-writing
description: Stage 7 of a research project - write, cite, verify and review the paper with Smart Writer, then prove its numbers. Use for drafting a review, a research paper or a thesis chapter inside a research project.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** `5-evidence/cards.txt`, `6-results/results.md` when there is a study. **Out:** `7-paper/draft.md` and its reports.

Smart Writer (Dr Mohamed Salah) does the writing, the citations and the review. This stage feeds it checked material and checks what comes out.

1. Fill `7-paper/notes.md`. This is the only place the writer takes facts from.
   - From stage 6: the design lines and every number of `results.md`, copied, not retyped from memory.
   - From stage 5: EVERY card that is `supported`, as `quote (paper, study type)`, under the point it serves.
   - The researcher's own methods: ask for the protocol, instruments, settings, temperatures, suppliers and the ethics number. Write what they give you.
   - What disagrees, and the limits.
2. Follow the command file `"${CLAUDE_PLUGIN_ROOT}/commands/new-paper.md"` with the folder `7-paper`. Open it and do its steps in order. It stops after the story spine and waits for the researcher: so do you. Its last step says stop: do not stop there, go on with step 3 here.
   Its paths that begin with the plugin folder are inside this kit.
3. When `references.bib` exists, fill `7-paper/keys.csv`: `key,paper`, one line for each citation key whose paper has cards in `5-evidence/text`. This ties each number to its own paper.
4. After the last writing round, the wording first: `python "${CLAUDE_PLUGIN_ROOT}/scripts/style_extra.py" 7-paper/draft.md`. It adds to `style-report.md`. Change a sentence only when the change is better and claims no more than before. Do not run it until it is empty. Then run:
   - `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_numbers.py" 7-paper/draft.md --evidence 7-paper/notes.md 6-results/results.md 3-design/design.md --cards 5-evidence/cards.txt --keys 7-paper/keys.csv --allow 7-paper/allowed.txt`
   - `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_overlap.py" 7-paper/draft.md 5-evidence/text --names 7-paper/names.txt`
   A number without evidence is corrected from the card or taken out. Add a number to `notes.md` only when the researcher gives it from their own records, never to make the check pass. `allowed.txt` is for names that hold a digit (Type 2), never for results.
5. Run the `citation-verifier` last, on the final wording. Then at once: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --reviewed`
   If a paragraph was rewritten after `review.md`, run the `reviewer` again first. No program sees that.
6. Each MAJOR point in `review.md` that is still open is the researcher's. Write their answer in `author-decisions.md`: `MAJOR 1: ...`
7. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --make-check`. Tell the researcher: open `7-paper/researcher-check.csv` in Excel, compare each sentence with its evidence, write `yes` or `no` and your name. You cannot fill in this file. For each `no`, correct the sentence and go back to step 4.
8. A Word file, when asked: `python "${CLAUDE_PLUGIN_ROOT}/skills/citations/scripts/format_refs.py" --help` shows how (needs Pandoc).

If a paragraph was written by the main session because a writer or checker stopped, say so to the researcher: that part had no second reader, and they read all of it.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 7`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
