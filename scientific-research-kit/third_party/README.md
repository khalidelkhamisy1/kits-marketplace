# Work of other people in this kit

## Smart Writer, by Dr Mohamed Salah (MIT)

Source: https://github.com/MoSalah-Dr/smart-writer, version 0.6.2, commit `cd76e6436363b7fdcc28a4405cdaf5ad3b770c5b` (2026-12-24).
His licence, notices, readme, change log and research report are in `smart-writer/`. Read `THIRD_PARTY_NOTICES.md` there: the four CSL citation styles are CC BY-SA 3.0, and the humanizer list comes from blader/humanizer (MIT).

His files, at the paths his plugin uses: `agents/` writer, citation-finder, citation-verifier, reviewer, abbreviation-checker; `commands/new-paper.md`; `skills/` academic-writing, citations, humanizer; `hooks/pipeline_hook.py`.

Changed by this kit: one line, `effort: high`, was added at the top of `agents/citation-verifier.md` and `agents/reviewer.md`. `hooks/hooks.json` is new and calls his hook as before. The icon and his plugin files were left out. Nothing else was changed. `scripts/style_extra.py` is ours: it adds wording checks beside his `style_lint.py` and does not touch it.

To update: copy the same paths from a newer version, add the two lines again, run `tests/run_all.py`, and write the new commit here.

Do not install Smart Writer beside this kit: the same agents and hook would load twice.

## Dr Mahmoud's course "AI for Research"

The three questions before starting, the parts of a clear request, the five steps of data cleaning, the choice of plot by question and the AI-use log follow his course, in our own words and with his permission. No code, text or data file of the course is included.
