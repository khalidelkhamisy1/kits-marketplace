# START HERE - Starter Kit Setup Protocol (for the AI)

You are setting this project up with the kits it needs, in one conversation. Read `SETUP.md` now.

## Hard rules for this protocol
- Four phases, in order. Each ends by stopping and waiting for the user.
- Talk to the user in their language; batch open questions; your recommendation first.
- Phases 1-2 are read-only: create no file, page or setting before the Phase 3 yes.
- Run each chosen kit through its own install skill (`<kit>:install`, or its `START-HERE.md` when the kits are
  folders). Never copy a kit's files yourself.
- If the project already has a harness, it is the base (SETUP rule 1); plug into it.

## Phase 1 - Interview (skip what the files already answer, and say so)
Look first: the rules files (`CLAUDE.md`, `AGENTS.md`), `.claude/` (settings, hooks, skills, agents), scripts and
check folders, `git status`, the main languages, and whether a Notion connector is connected (one Notion search).
Then ask, in one batch:
1. **What is this project and what will the agent do here?** (code, research, writing, notes, a mix)
2. **Shared answers** for every kit -> `{{RULES_FILE}}`, `{{SCRIPTS_DIR}}`, `{{SKILLS_DIR}}`, `{{AGENTS_DIR}}`,
   models for strong / mid / cheap work (`{{TOP_MODEL}}`, `{{MID_MODEL}}`, `{{CHEAP_MODEL}}`), the language
   for the user and for pages (`{{LANGUAGE}}`).
3. **Second brain:** wanted? If yes, Notion (when connected) or a markdown folder.
4. **Anything to leave out**, and anything already tried that failed.

## Phase 2 - Design (in chat, compact)
- The kits you recommend, in `SETUP.md` order, each with one line why (rule 3), and the ones you leave out and why.
- For each recommended kit: what its own Phase 2 would show (read its `START-HERE.md`): files, pages, hooks and
  rules lines it would add, filled with the shared answers.
- Conflicts between kits (two hooks on one event, two rules lines saying different things) and how you resolve
  them.
Stop. One explicit yes covers the whole design (rule 4).

## Phase 3 - Build, kit by kit
For each kit in order:
1. Start its install skill and tell it the shared answers and that its design was approved in the setup
   (rule 2, rule 4); answer its remaining Phase 1 questions from the user, asking only what is new.
2. Let it build (its Phase 3) and prove (its Phase 4). Show its proof output.
3. On a failure, stop: say which kits are done, which is broken, which are left (rule 6).

## Phase 4 - Report
The table from rule 7, then the first thing to try in the new setup (for example the second brain's ingest
command on one real source). Claim nothing not shown in Phase 3.
