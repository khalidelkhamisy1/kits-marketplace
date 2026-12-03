---
name: paper-ingest
description: "Turn papers (PDF, Word, PowerPoint, Excel, HTML, EPUB) into page-anchored text; scanned pages go through local OCR."
argument-hint: "<papers folder> <text folder> [--force]"
disable-model-invocation: true
---

Run this read-only check from research-kit, then tell the user what it found, in their language:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/install/kit/scripts/paper_ingest.py" $ARGUMENTS
```

Needs PyMuPDF and MarkItDown (and Tesseract for scanned pages): if the script reports a missing library, name the install and ask before running it. For Arabic papers set OCR_LANG=eng+ara and TESSDATA_PREFIX to the folder with ara.traineddata. Show the summary: pages, paragraphs, OCR pages, pages that NEED OCR.

- If an argument is missing, ask the user for it instead of guessing. Run `--help` or read the script's docstring
  if the usage is unclear.
- Exit 1 means the check found something, not that it crashed. Change no files.
