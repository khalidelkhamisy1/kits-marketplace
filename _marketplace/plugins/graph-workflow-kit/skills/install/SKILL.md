---
name: install
description: "Installs the Graph Workflow Kit into the current project by running its interview-design-build-prove protocol. Turns a straight-line agent ('do A, then B, then C') into a graph: independent jobs fan out on a cheap model, plain code merges them for free, skeptics verify before anything reaches you, and one strong model judges. Built on Claude Code dynamic workflows (the `Workflow` tool, `.claude/workflows/`). Use when the user asks to install, set up, add or apply graph-workflow-kit or the Graph Workflow Kit method. Arabic requests too: سير عمل متوازي، وكلاء بيشتغلوا مع بعض، workflow، تفريع المهام."
---

# Graph Workflow Kit: install

The whole kit is in the `kit/` folder next to this file (this skill's base directory + `/kit`).

1. Read `kit/START-HERE.md` and follow it exactly: its phases in order, its stop after each phase,
   and its hard rules. Nothing is created in the user's project before the Phase 3 yes.
2. Wherever the kit says "copy this folder into your project" or uses a path that starts with
   `graph-workflow-kit/`, read that file from this skill's `kit/` folder instead. Copy into the user's
   project only the files Phase 3 names, to the places the interview chose.
3. If the user wants the method only, without installing anything, read `kit/GRAPHS.md` and apply it.
4. Talk to the user in their own language.
5. This plugin also ships guards that are OFF in every project until the user turns them on. Offer them in
   Phase 2; on a yes, write `.claude/kit-guards.json` in the project with {"workflow-guard": true} (keep other keys):
   - `workflow-guard`: asks you before every sub-agent spawn and denies workflow agents with no model or a banned model.

Made and Developed by Dr. Refaat and Dr. Khaled.
