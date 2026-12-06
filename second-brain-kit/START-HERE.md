# START HERE - Second Brain Kit Install Protocol (for the AI)

You are giving this project a model-maintained wiki with a no-model checker. Read `SECOND-BRAIN.md` now; read
`scripts/` and `templates/` only in Phase 3.

## Hard rules for this protocol
- Four phases, in order. Each ends by stopping and waiting for the user.
- Talk to the user in their language; batch open questions; your recommendation first.
- Phases 1-2 are read-only: create no file, page or database, change no setting, before the Phase 3 yes.
- If the project already has a harness (rules file, hooks, gate, source copies), plug into it: add checks to
  its gate, never a second hook chain. Hooks and gates: `harness-kit`. Quote checks: `agent-pipeline-kit`.

## Phase 1 - Interview (skip what the files already answer, and say so)
0. **Where the pages live** -> `{{STORE}}`:
   - **Notion** (recommended when a Notion connector is connected: check by searching Notion once; if it is not
     connected, say the user can connect it with `/mcp` and continue with markdown if they prefer not to).
   - **Markdown folder** in the repo (works offline, versioned with git; needs no account).
   Sources stay local files in both modes; only the pages move.
1. **Folders:** sources folder -> `{{RAW_DIR}}`; manifest path -> `{{MANIFEST}}` (default `.wiki/manifest.json`, or
   reuse a hash the project already stamps on source copies). Markdown mode: wiki folder -> `{{WIKI_DIR}}`.
   Notion mode: the brain's name -> `{{BRAIN_NAME}}` (default "Second Brain"), and Private or a teamspace.
2. **Rules file** always loaded by the agent -> `{{RULES_FILE}}`; the folder for check scripts -> `{{SCRIPTS_DIR}}`.
3. **Hub pages** exempt from property/frontmatter and orphan checks -> `{{HUB_PAGES}}` (default Index, Hot, Log).
4. **Hot cache** path (a local file in both modes, so the start hook prints it with no network) -> `{{HOT_FILE}}`;
   who refreshes it (end-of-day job, ingest command, by hand).
5. **Other repos** that should read this wiki -> list; the wiki's path or Notion link -> `{{WIKI_PATH}}`.
6. **Size today:** number of sources. Under ~50: say the dead-zone warning plainly.
7. **Edit cap** per ingested source -> `{{EDIT_CAP}}` (default 15). **Skill folders** the agent loads (project,
   user, installed plugins list) -> the arguments for `skill_overlap.py`.
8. Notion mode only, for the rules block: the owner in one line (`{{OWNER_ONE_LINE}}`), the page language rule
   (`{{LANGUAGE_RULE}}`), and this week's focus (`{{THIS_WEEK}}`). Then ask whether they will give the checker
   API access (an internal integration token in `NOTION_TOKEN`, the database id in `NOTION_DB`); without it the
   lint runs only when a person asks the AI to walk the checklist, and every report must say it was not scripted.
9. **Map size** (rules 19-21): the always-loaded rules file's line cap -> `{{MAP_LINES}}` (default 200); which of its
   blocks belong to one folder (path rules) or are procedures (skills); do the skills have a `Gotchas` section.

## Phase 2 - Design (in chat, compact)
- Table: rule 1-21 -> applies here? -> what exists already (file, line) -> add / skip / already covered.
- Notion mode: the structure from `templates/notion-structure.md` (page, Wiki database, properties, views) and the
  filled rules block from `templates/notion-rules-block.md`. Markdown mode: which checks join an existing gate and
  which run from `wiki_lint.py`; offer `vault-rules-kit` for the vault's rules file.
- The deny rule for `{{RAW_DIR}}` and where it goes.
Stop. Build only after an explicit yes.

## Phase 3 - Build
Both modes:
- `templates/hot.md` -> `{{HOT_FILE}}`, filling `{{DATE}}`, `{{CURRENT_WORK}}`, `{{LAST_CHANGE}}`,
  `{{OPEN_QUESTION}}` from today's state; make the session-start hook print it.
- `templates/hooks.md` -> the raw deny rule and the session-start brief, merged into existing settings.
- `templates/one-brain-block.md` -> each repo from question 5, filled with `{{WIKI_PATH}}`.
- `scripts/skill_overlap.py`: run `--selftest`, then on the skill folders from question 7; show the rival pairs
  and merge each only on the user's yes. Add it to the end-of-day or lint job.
- Edit cap: write `{{EDIT_CAP}}` into the ingest command; a pre-edit hook (or the gate) asks before any change that
  adds a permission allow rule (rule 17).

Markdown mode:
- Copy `scripts/wiki_lint.py`; set `WIKI_RAW`, `WIKI_DIR`, `WIKI_MANIFEST`; run `--selftest`, show the output.
  Or port only the missing checks into the existing gate, with one test case each.
- `templates/ingest-command.md` -> the agent's command folder (human-triggered only); the post-edit lint hook.
- One line in `{{RULES_FILE}}`: "Every hard claim ships with a quote line; the linter decides, not the model."

Notion mode:
- Create the page, the Wiki database, its properties and views, and the Index hub page with the Notion connector,
  exactly as designed. Read the database back and show its link and properties; that link is `{{WIKI_DB_URL}}`.
- Copy `scripts/wiki_lint.py`, `scripts/notion_lint.py` and `scripts/notion_snapshot.py` together (each imports
  the one before it); run every `--selftest` and show the output.
- With checker access: the ingest command ends with `notion_snapshot.py` and a commit of the snapshot folder, so git
  still shows what each ingest changed (rule 10).
- `templates/ingest-command-notion.md` -> the agent's command folder (human-triggered only).
- `templates/notion-rules-block.md`, filled, -> `{{RULES_FILE}}` (and a second rules file for another AI tool,
  such as `AGENTS.md`, if the project has one).
- With checker access: a post-tool hook on the Notion connector's create/update page tools runs
  `notion_lint.py lint` (exit 2 sends the findings back to the agent). Never write the token into a file.

## Phase 4 - Prove
- Markdown mode: copy two pages to a scratch folder, plant a false quote, a broken link, a missing source, a TODO,
  and edit a raw file after ingest; show the linter output listing each. Show a clean run on the real wiki.
- Notion mode: create one real page from one real source with the ingest command; show it in Notion (link) and
  show `notion_lint.py lint`. With checker access, add a planted false quote to that page, show it caught, then
  remove it. Without access, say plainly that the scripted lint did not run.
Report what ran; claim nothing not shown.
