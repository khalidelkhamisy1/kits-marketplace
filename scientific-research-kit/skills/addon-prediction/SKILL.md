---
name: addon-prediction
description: Add-on for research data - build and fairly judge a prediction model or patient groups from a table (classification, regression, clustering). Use when a researcher asks for machine learning on their data.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** a clean table. **Out:** `6-results/models/<name>.settings.json` and `<name>.result.json`. An extra part of stage 6; it follows the same rules on raw data and the locked plan.

1. Ask what decision the prediction would help. No decision: say that a plain comparison (stage 6) answers more.
2. Count the rows and the cases in the smaller class. Fewer than about 10 cases per input: an exercise, not evidence. Say it before running.
3. Write the settings file. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/model_eval.py"` to see its form. Ask the researcher:
   - which mistake is worse, a missed case or a false alarm. That sets the pass mark, and it is written BEFORE the run.
   - which inputs are known at the moment of prediction. Anything measured after the outcome, or made from it, is out.
   - in which columns zero means "not measured".
4. Libraries: Look for `.venv` in the project; if it is missing: `python -m venv .venv`. Then `.venv/Scripts/python -m pip install scikit-learn pandas numpy`, after a yes.
5. Run: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/model_eval.py" 6-results/models/<name>.settings.json 6-results/raw/data.csv 6-results/models/<name>.result.json --decisions 6-results/decisions.csv` (`.venv/bin/python` on a Mac or Linux). Report every warning it prints, the baseline beside the model, and the 95% interval.
6. Do not try settings until it passes. Each extra try gets a new file name, and the number of tries is reported.
7. Groups: the method always returns groups. Claim nothing unless they are more separate than the made-up data without groups; do not name patient types without outside proof.

Say in the paper: tested inside one dataset. A real claim needs data from another place. An important input is not a cause.
