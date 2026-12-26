---
name: stage-4-assays
description: Stage 4 of a research project - decide which tests, kits and measurements are worth their cost. Use for ELISA, PCR, histology or other assay choices and budgets.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** `3-design/design.md`, the budget in `1-define/define.md`. **Out:** `4-assays/assays.csv`, `4-assays/decision.md`, `4-assays/judge.md`.

1. List EVERY assay the researcher thinks of, one row each in `assays.csv`:
   `assay, question it answers, if the result is negative, sample, samples, cost per sample, where, decision, reason`
2. Costs come from the researcher or a supplier's offer. Never estimate a price.
3. For every row ask: "If this comes out negative, what changes in the paper?" Nothing changes: decision `drop`.
4. Two assays that answer the same question: keep the one that measures it more directly. Say which one, and why.
5. Messenger RNA is not protein, and protein amount is not activity. If the claim is about activity, keep an assay of activity.
6. The assay of the primary outcome is never dropped to save money. If the budget does not cover it, go back to the design.
7. Check that the sample is enough for all kept assays from the same animal or patient, and that its storage suits each one. Ask the laboratory.
8. Start the agent `judge` with: stage 4, this folder. It writes `judge.md`. Show the researcher each point, one at a time. THEY answer; write their words after `ANSWER n:` on the same line. You may explain a point, never answer it.
9. Show the total. The researcher decides; write the name after `Decided by:` in `decision.md`.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 4`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
