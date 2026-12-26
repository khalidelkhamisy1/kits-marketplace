---
name: stage-6-results
description: Stage 6 of a research project - clean the data, run the planned statistical tests and draw the figures. Use for data analysis, statistics, graphs or a results table.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** the design, one data file. **Out:** `6-results/plan.json`, `columns.csv`, `decisions.csv`, `results.md`, figures, `judge.md`, `reading.md`.

The programs marked [lib] need extra libraries. Run them with the project's own Python: `.venv/Scripts/python` on Windows, `.venv/bin/python` on a Mac or Linux. Look for `.venv` in the project. If it is missing, show these two lines and wait for a yes:
`python -m venv .venv` and `.venv/Scripts/python -m pip install scipy numpy matplotlib` .

## Plan first

1. Do not open the data yet. Ask the researcher for the column names and what each holds. Write `columns.csv`: `column, type, min, max, allowed, unit, role, missing ok`. The limits are what is possible in life; the researcher gives them.
2. The data file is `6-results/raw/data.csv`: one row per animal, patient or dish; one column per measurement; an id column. The researcher puts it there. Blank cells stay blank.
3. Write `plan.json` from the "Planned analysis" line of `design.md`. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/analyse.py"` to see the tests and the form. One primary analysis, or as few as the question allows.
   - two separate groups: `welch_t`. Three or more: `anova`, with `"control"` when all are compared with one control; `welch_anova` when you do not know that the spreads are alike.
   - ranks, scores, or a measurement known from the literature to be lopsided: `mann_whitney`, `kruskal`. The same subjects twice: `paired_t`, `wilcoxon`.
   - counts: `fisher` for 2 x 2 with `"positive"` = the outcome counted, `chi_square` for bigger tables. Two measurements: `pearson`, `spearman`.
   - choose from what is known about the measurement, never from a look at these data.
   - several times per animal, three or more conditions on the same subjects, litters, survival curves, dose-response curves: not covered. See "With a statistician" below.
4. Start the agent `judge` with: stage 6, this folder. It writes `judge.md`. Show the researcher each point, one at a time. THEY answer; write their words after `ANSWER n:` on the same line. You may explain a point, never answer it.
5. If the data already exist, or anyone has looked at them, write it in the plan as `"data seen before": "yes, ..."`.
6. Show the plan. After the researcher's yes run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/analyse.py" lock 6-results/plan.json`

## Then the data

7. Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_data.py" 6-results/raw/data.csv 6-results/columns.csv --decisions 6-results/decisions.csv`
8. For EVERY line it prints, ask the researcher. A strange value is real and rare (`keep`) or an error (back to the lab book, then `correct` or `exclude`). Write their decision, reason and name in `decisions.csv`: `row, column, value, decision, new value, reason, by`. Never decide yourself. Never fill a gap with an average.
9. [lib] Run: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/analyse.py" run 6-results/plan.json 6-results/raw/data.csv --decisions 6-results/decisions.csv`
10. [lib] Figures: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/figure.py" groups 6-results/raw/data.csv 6-results/figures/fig1.png --outcome ... --group ... --unit ... --decisions 6-results/decisions.csv`
    `groups` for separate groups, `relation` for two numbers, `course` for times. Never ask an image generator for a data figure.
11. Another test after seeing the results is allowed only as `"role": "exploratory"` with the reason in `"added"`.
12. With the researcher fill `reading.md`. Start with the size of the effect and its interval, then P. A P above 0.05 means "not shown", not "no effect". A correlation is not a cause.

## With a statistician

For a design the program does not cover: steps 1, 2, 5, 7 and 8 stay the same. The researcher sends the question, `design.md` and the cleaned data. They fill in `statistician.md` before the data are opened here, and put the statistician's results, with every number, in `results.md`. Then steps 10 and 12.

## Close the stage

Run: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" . --stage 6`

- PASS: tell the researcher what was finished, and stop. Do not begin the next stage in this session.
- NOT CLOSED: fix every line it lists that is yours. Ask the researcher for every line that is theirs. Run it again.
- The same line three times: stop, show the line, and let the researcher decide.
