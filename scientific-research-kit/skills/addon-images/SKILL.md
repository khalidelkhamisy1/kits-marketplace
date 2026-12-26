---
name: addon-images
description: Add-on for research pictures - sort cell, tissue or X-ray images into classes with a small network and check what it looked at. Use when a researcher asks for image analysis or deep learning on pictures.
---

Work in the project folder (the one with `research-kit.json`). Answer in the researcher's language. Files are in English unless the paper is not.

**In:** pictures with a known label. **Out:** `6-results/images/<name>/` with `result.json` and maps.

1. Patient pictures: ask for the ethics approval, and that names are off the pictures, burned-in text too. No approval: stop.
2. Write `6-results/images/images.csv`: `file, unit, label, source, split`. Unit = patient or animal. All pictures of one unit go in one split: about 70% train, 15% validation, 15% test.
3. Libraries: Look for `.venv` in the project; if it is missing: `python -m venv .venv`. Then `.venv/Scripts/python -m pip install torch numpy pillow`, after a yes (a large download).
4. Run: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/image_model.py" check 6-results/images/images.csv`. Correct EVERY line. A line about the source means the model could learn the machine instead of the disease: more pictures are needed, not another model.
5. Train once: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/image_model.py" train 6-results/images/images.csv 6-results/images/run1`. It opens the test part once. A second try goes in a new folder and is reported.
6. Make maps for at least ten test pictures, five right and five wrong: `.venv/Scripts/python "${CLAUDE_PLUGIN_ROOT}/scripts/image_model.py" map 6-results/images/images.csv 6-results/images/run1 <picture file>`. The researcher, not you, says whether the red part is the right place.
7. Report the table of right and wrong per label beside "always the commonest label", the number of patients and not only of pictures, and that it was not tested elsewhere.

Counting or measuring (areas, cells, bands) is a job for ImageJ with fixed settings written down; say so instead of training a model.
