---
name: stage-5-evidence
description: Stage 5 of a research project - search papers, fetch the open ones, read them and make evidence cards with exact quotes. Use for a literature search, reading PDFs or collecting evidence for a review.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** the question, or the outline of the review. **Out:** `5-evidence/cards.txt`, `support.csv`, `coverage.md`, papers in `text/`.

## Collect

1. Write in `coverage.md` what enters and what stays out (study types, years, species) BEFORE searching.
2. Run at least three searches: `python "${CLAUDE_PLUGIN_ROOT}/scripts/find_papers.py" search 5-evidence "words" --years 2016-2026`
3. Go through EVERY row of `papers.csv`. Put the most relevant first and give your reason. The researcher writes `yes` in `want`; you never leave a paper out on your own.
4. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/find_papers.py" fetch 5-evidence`
   A paper that is not open: the library, or the letter in `requests/`, which the researcher sends. Legal copies only.
5. PDFs the researcher has go in `5-evidence/pdf/`. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/paper_ingest.py" 5-evidence/pdf 5-evidence/text`
   If it asks for a library, show the install line and wait for a yes. A scanned page needs Tesseract; its quotes must be compared with the picture.

## Card

6. Write the points the paper or review needs in `coverage.md`, one line each.
7. For each point run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/paper_search.py" 5-evidence/text "words"`
8. For each paper with hits, start the agent `reader` with ONE paper file and the points. Start one reader at a time. If it cannot finish, make the cards of that paper yourself and log it: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stop "cards of <paper> | <model> | what is done | what is missing"`
9. Put the cards it returns in `cards.txt`: `paper | line | study type | exact quote`
10. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/cards.py" 5-evidence/cards.txt 5-evidence/text --draft-support 5-evidence/support.csv`
    Correct every line that is not OK. CUT: take the whole sentence. SECOND-HAND: find the original paper. FAIL: delete the card. MOVED: put in the line number it gives. BAD: write the card again in the form of step 9. OCR: the researcher compares the quote with the picture of that page; after they say it is the same, add the line `# ocr-checked: <paper> p<page>` to `cards.txt`.

## Meaning

11. Start the agent `support-checker` with this folder. It reads around every quote and fills `support.csv`.
12. `not supported` or `cannot tell`: delete the card, or open the paper and make a better one. Then steps 10 and 11 again for the new ones.
13. Look for papers that disagree: one more search with words such as "no effect", "failed", "contradictory". Write what you found, or which search found none, after `Papers against our view:` in `coverage.md`.

A systematic review needs more: a registered protocol, two people choosing papers apart, and a count of every paper left out with the reason. Say so if that is what the researcher wants, and use `search-log.csv` for the counts.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 5`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
