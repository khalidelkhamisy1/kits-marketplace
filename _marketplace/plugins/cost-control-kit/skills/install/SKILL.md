---
name: install
description: "Installs the Cost Control Kit into the current project by running its interview-design-build-prove protocol. Cuts what an AI coding-agent session costs without cutting quality: measure first, then attack the meter that dominates. Use when the user asks to install, set up, add or apply cost-control-kit or the Cost Control Kit method. Arabic requests too: تقليل التكلفة، فلوس الجلسة، التوكنز، الاستهلاك غالي."
---

# Cost Control Kit: install

The whole kit is in the `kit/` folder next to this file (this skill's base directory + `/kit`).

1. Read `kit/START-HERE.md` and follow it exactly: its phases in order, its stop after each phase,
   and its hard rules. Nothing is created in the user's project before the Phase 3 yes.
2. Wherever the kit says "copy this folder into your project" or uses a path that starts with
   `cost-control-kit/`, read that file from this skill's `kit/` folder instead. Copy into the user's
   project only the files Phase 3 names, to the places the interview chose.
3. If the user wants the method only, without installing anything, read `kit/COST-RULES.md` and apply it.
4. Talk to the user in their own language.
5. This plugin also ships guards that are OFF in every project until the user turns them on. Offer them in
   Phase 2; on a yes, write `.claude/kit-guards.json` in the project with {"test-filter": true} (keep other keys):
   - `test-filter`: bare test commands (pytest, npm test, go test) return only their failure lines; the full log is kept.

Made and Developed by Dr. Refaat and Dr. Khaled.
