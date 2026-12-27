# START HERE - Vibe Coding Kit Install Protocol (for the AI)

You are setting up a full build flow for a project that an AI agent codes. Read `WORKFLOW.md` and `CREDITS.md` now; read
`skills/*/SKILL.md` and `vendor/skills/engineering/README.md` in Phase 2, `templates/` in Phase 3.

## Rules for you
- Speak the user's language, in plain words. The user may not read code.
- Create nothing before the yes at the end of Phase 2. Read-only checks are fine.
- Never edit a file in `vendor/`. Our additions go into the project's own files.
- Installing a program asks first: name, source, size.
- An existing rules file, hook or settings file is added to, never replaced.
- Report every check as ran and passed, failed, or did not run.

## Phase 1 - Interview
Look first: existing rules file, tests, hooks, issue tracker, installed skills. Then ask everything open in one batch.
1. **Project:** name -> `{{PROJECT_NAME}}`; what it does and for whom; rules file -> `{{RULES_FILE}}`; scripts folder ->
   `{{SCRIPTS_DIR}}`.
2. **Commands:** how to run it, test everything, test one file, check types -> `{{RUN_COMMAND}}`, `{{TEST_COMMAND}}`,
   `{{TEST_ONE_COMMAND}}`, `{{TYPECHECK_COMMAND}}`. None yet? Say so; the first ticket creates them.
3. **Tickets:** GitHub, GitLab or local files. `gh` or `glab` is needed only for the first two.
4. **Owner:** who tries features on screen, and in which language the steps are written -> `{{OWNER}}`,
   `{{OWNER_LANGUAGE}}`.
5. **Agents at a time** when building a whole spec -> `{{MAX_BUILDERS}}` (default 1).
6. **Security:** is `security-audit-kit` installed here? It supplies the access matrix, scan gate and reviewer. Its
   interview covers data, secrets and money; do not ask twice. Access matrix path -> `{{ACCESS_MATRIX_PATH}}`.
   **Data:** does the app store any, and in which database? Back-end map path -> `{{BACKEND_MAP_PATH}}` (default
   `docs/backend-map.md`).
   **Whole app:** system map path -> `{{SYSTEM_MAP_PATH}}` (default `docs/system-map.md`). Do not ask its questions here;
   `system-design` asks them after the project interview.
7. **Name clashes:** list installed skills with the same names as the vendored ones (`code-review`, `grilling`, `tdd` and
   others, at user and project level). The user decides which stay.
8. **Tools present:** `git --version`, `python --version`, `bash --version` (Git Bash on Windows; two skills ship bash
   scripts), `claude --version` (the guard needs 2.1.295 or later).
9. **Where the agent runs:** on this machine, WSL2, a container or a virtual machine. Say plainly that the guard is not
   isolation, and which keys the agent can reach today.

Stop for the answers.

## Phase 2 - Design
Show one page:
- The five entry points first: `ask-matt`, `grill-with-docs`, `to-spec`, `to-tickets`, `implement`. The rest work on their
  own or when needed.
- The two lanes, with one example of each from this project.
- Kits installed first: `security-audit-kit`, `karpathy-coding-kit`. What is lost without each.
- The rules block, filled (at most 100 lines), the standards file and the hook entry.
- What the guard blocks, what it asks about, and what it cannot see.
- What changes in the user's day: what they type, what they check on screen.

Stop for an explicit yes.

## Phase 3 - Build
1. Install the missing kits the user approved, each through its own `START-HERE.md`.
2. Skills: installed as a plugin (the normal way), all 33 are already there under `vibe-coding-kit:<skill>`. An AI tool
   without plugins: copy each folder of `vendor/skills/engineering`, `vendor/skills/productivity` and `skills/` into the
   project's skills folder. Copied skills have no prefix, so remove `vibe-coding-kit:` in the copies of our six skills
   and in the rules block, never in the vendored ones, and tell the user to type the names without it.
3. Copy the five scripts to `{{SCRIPTS_DIR}}` and run each with `--selftest`; show the output. Run `vendor_check.py`
   against this kit's `vendor/`.
4. Add `templates/rules-block.md`, filled, to `{{RULES_FILE}}`. Save `templates/coding-standards.md` as
   `CODING_STANDARDS.md` in the project root, or merge it into the existing one.
   Skills copied by hand: also copy `templates/system-map.md` and `templates/backend-map.md` to `{{SCRIPTS_DIR}}`. The maps
   themselves are written later, by `system-design` and `backend-map`. No stored data: leave out the Back end rules, the data line of the
   rules block and `map_check.py`.
5. Add the guard to the **project's** `.claude/settings.json`, next to existing hooks:
   ```json
   {"hooks": {"PreToolUse": [{"matcher": "Bash|PowerShell|Edit|Write|NotebookEdit", "hooks": [
     {"type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/{{SCRIPTS_DIR}}/command_guard.py\"",
      "timeout": 15, "onFailure": "block"}]}]}}
   ```
   `onFailure` makes a crash or a missing Python block too. The plugin does not switch the guard on by itself, because
   that would stop every other project on a machine without Python.
6. Ask the user to type `/vibe-coding-kit:setup-matt-pocock-skills`. It is theirs to start.

## Phase 4 - Prove
Show the output of each line, in a throwaway copy or branch:
- The guard refuses a forced push and a recursive delete, asks before a normal push, and lets a status command through.
- The guard still blocks when it breaks: point the hook at a copy with a planted error, try a harmless command, restore.
- `ticket_check.py` refuses a ticket with no security line and accepts a complete one.
- `map_check.py` refuses a map that names a function that does not exist, and an empty map (when data is stored).
- `system_check.py` refuses the empty template, and with `--final` a page with an answer still marked `(guess)`.
- The scan gate blocks a planted mistake on a commit, also from a second work folder made with `git worktree add`.
- Three skills open by full name: one vendored, `system-design`, and `ask-matt` typed by the user.
- Take one small ticket through the light lane with the user, up to their check on screen.

Finish with: what is installed, what did not run and why, and the first thing to type.
