---
name: install
description: "Installs the Starter Kit into the current project by running its interview-design-build-prove protocol. Sets a project up with the kits it needs in one conversation: one interview, one design you approve, then each kit's own install in the right order (harness first, then safety, cost, knowledge, code, agents, work). Use when the user asks to install, set up, add or apply starter-kit or the Starter Kit method. Arabic requests too: جهّز المشروع ده، ابنيلي الهارنس والسكند برين وكل حاجة، سطّب الـ kits المناسبة، إعداد مشروع جديد."
---

# Starter Kit: install

The whole kit is in the `kit/` folder next to this file (this skill's base directory + `/kit`).

1. Read `kit/START-HERE.md` and follow it exactly: its phases in order, its stop after each phase,
   and its hard rules. Nothing is created in the user's project before the Phase 3 yes.
2. Wherever the kit says "copy this folder into your project" or uses a path that starts with
   `starter-kit/`, read that file from this skill's `kit/` folder instead. Copy into the user's
   project only the files Phase 3 names, to the places the interview chose.
3. If the user wants the method only, without installing anything, read `kit/SETUP.md` and apply it.
4. Talk to the user in their own language.

Made and Developed by Dr. Refaat and Dr. Khaled.
