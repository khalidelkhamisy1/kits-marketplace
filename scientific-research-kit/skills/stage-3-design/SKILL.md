---
name: stage-3-design
description: Stage 3 of a research project - hypothesis, groups, experimental unit, randomisation, blinding, primary outcome and sample size, before any experiment. Use for study design, protocol writing or power calculation.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** `2-question/question.md` (or `define.md`). **Out:** `3-design/design.md`, `3-design/sample-size.json`, `3-design/judge.md`.

1. Fill `design.md` line by line with the researcher. Explain each term in one sentence when you ask for it.
   - **Hypothesis:** one sentence that a result could contradict.
   - **Experimental unit:** the thing that is randomised: an animal, a patient, a culture made on a separate day. Three readings of one animal are one unit. Animals treated through a shared cage or litter: ask which one was randomised.
   - **Groups:** include the control that rules out the most ordinary explanation (vehicle, sham, standard drug).
   - **Primary outcome:** one. The others are secondary.
   - **Random allocation** and **Blinding:** how, and who does not know the groups when measuring.
   - **Exclusion rules:** written now, not after seeing the values.
   - **Confounders:** what else could make the groups differ, and what is done about it.
2. Animals: open `"${CLAUDE_PLUGIN_ROOT}/skills/academic-writing/references/arrive-2.md"` and check EVERY Essential item against `design.md`. Doses, routes and schedules come from the researcher or from a card with its page, never from memory.
3. Sample size. Ask for the smallest difference that would matter in practice, and take the spread (SD) from a paper with its page or a pilot. The effect seen in a small pilot is too unsteady to plan on.
   Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/sample_size.py"` to see the designs, then the right one with `--save 3-design/sample-size.json --source "..."`
   Each treatment against one control: use `two-means` with `--comparisons <number of treatments>`, not `anova`. Also use `--comparisons` when more than one comparison is primary, and `--dropout` for expected losses.
4. Read the result aloud with its assumption: "n per group is enough only if the true effect is at least this big."
5. The program does not cover repeated measures, clusters, crossover or unequal groups. For those, write the question after `Questions for a statistician:` in `design.md` and do not invent a number. When a statistician has answered, write the name, date, method and the number per group after `Sample size by a statistician:`. The stage then closes without `sample-size.json`.
6. Start the agent `judge` with: stage 3, this folder. It writes `judge.md`. Show the researcher each point, one at a time. THEY answer; write their words after `ANSWER n:` on the same line. You may explain a point, never answer it.
7. `Read by:` is the supervisor or statistician who read the design, with the date. A model's name is not an answer.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 3`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
