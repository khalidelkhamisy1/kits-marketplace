# START HERE - Security Audit Kit Install Protocol (for the AI)

You are adding security to a project in two parts: **build-time** (rules, risk register, scan gate, reviewer) and **audit**
(the review before delivery). Read `BUILD-SECURITY.md`, `RISK-CHECKLIST.md` and `AUDIT-RULES.md` now;
`TOOLS-BY-STAGE.md`, `AGENTS-BY-STAGE.md` and `skill/security-audit/SKILL.md` in Phase 2; `templates/` in Phase 3.
The user may want one part only; ask first and skip the questions of the other.

## Hard rules for this protocol
- Four phases, in order. Each ends by stopping and waiting for the user.
- Talk to the user in their language; batch open questions; your recommendation first.
- Phases 1-2 are read-only: create no file, change no setting, before the Phase 3 yes.
- Plug into the existing harness; never replace a hook. Failure library and guard: `harness-kit`. Secrets, untrusted
  content and the control review: `zero-trust-kit`. Spawn budget: `cost-control-kit`.
- Copy the skill as published; do not edit its files. Project choices live in the scope sheet and the rules file.
- Installing a scanner, a runtime or a Linux layer asks the user first, naming what, from where and how big.
- Explain every risk and every blocked result in plain words. The user may not read code.
- Never run a full audit during install. The pilot in Phase 4 is guidance mode only.

## Phase 1 - Interview (skip what the files already answer, and say so)
1. **Skill home:** user-level (every project) or this project only -> `{{SKILL_HOME}}`. Recommend user-level when the
   user has several repositories.
2. **Runtime:** is Node 18+ installed? The validators also need no-follow file protection: Linux or macOS, or a Linux
   layer on Windows. If none is present, say the validators will not run and the report must say so (rule 11).
3. **Target:** the repository to audit first -> `{{TARGET_REPO}}`, a short name -> `{{TARGET_NAME}}`.
4. **Output:** a folder outside the repository for run files -> `{{OUTPUT_DIR}}` (recommend a sibling folder per repo).
5. **Sandbox:** what can run target code with no network and a read-only target (container, VM, OS sandbox)
   -> `{{SANDBOX}}`. "None" is a valid answer: execution is then off and facts become `needs_validation`.
6. **Never touch:** live sites, production databases, real accounts, paid services -> `{{OUT_OF_SCOPE}}`.
7. **Known boundaries:** who uses the system, what data is sensitive, what is public -> `{{KNOWN_BOUNDARIES}}`.
8. **Budget:** most agents (or spend) one full audit may use -> `{{AGENT_BUDGET}}`.
9. **Owner and cadence:** who triages findings -> `{{FINDINGS_OWNER}}`; when to audit again -> `{{AUDIT_CADENCE}}`.
10. **Rules file:** the always-loaded rules file -> `{{RULES_FILE}}`.

Build-time part:
11. **Project:** name -> `{{PROJECT_NAME}}`, main branch -> `{{MAIN_BRANCH}}`, scripts folder -> `{{SCRIPTS_DIR}}`.
12. **Data and people:** what would hurt someone if it leaked -> `{{SENSITIVE_DATA}}`; who uses the app, and for each kind of
    record who may read, change and delete it (this fills the access matrix -> `{{ACCESS_MATRIX_PATH}}`).
13. **Secrets and money:** which keys exist and where they live; what can spend money, and the ceiling.
14. **Where it runs:** website, server, installed app. It decides which rows of `RISK-CHECKLIST.md` and
    `TOOLS-BY-STAGE.md` apply.
15. **Who decides on a risk** -> `{{SECURITY_OWNER}}`: a person, never the agent.
16. **Programs:** run `python scripts/get_tools.py` from this kit (it only looks). Show the missing ones with source and
    size, the three core ones first, then the ones that fit the answer to 14. Ask one yes for the list.
17. **Packages:** does the project use any? Minimum age for a new one (14 days is our judgement, not a measured number).
    Names that must never be sent to a public registry.
18. **Server check:** where the code is hosted, and may a required check be added to the main branch?

Ask all open questions in one batch. Stop for the answers.

## Phase 2 - Design (in chat, compact)
- Where the skill folder goes (`{{SKILL_HOME}}/security-audit`) and whether the validators can run there.
- The filled scope sheet, as it will be saved next to `{{OUTPUT_DIR}}`.
- The one line for `{{RULES_FILE}}`: "Security questions use the security-audit skill in guidance mode; a full audit
  only on an explicit ask, scope in <scope file>, output outside the repo."
- How results come back: one failure-library case per fixed finding (`harness-kit`), control-review updates for
  findings about the agent's own setup (`zero-trust-kit`), the budget stop (`cost-control-kit`).
- Build-time: the risks that apply, in plain words; the filled access matrix; which scanners run and what happens without
  them; the rules block (`templates/project-security-rules.md`, filled); the server check; which optional agents fit.
- A method-vs-domain table: what came from the skill as published, what was filled from this project.
Stop. Build only after an explicit yes.

## Phase 3 - Build
Build-time part:
- Get the programs the user agreed to: `python scripts/get_tools.py --install core <others>`; `--bin` and `--apps` change the
  folders. Show the output. A line that says MISSING stays open: say why, never look for the file on another site.
- Fill `templates/risk-register.md`, `templates/access-matrix.md` and keep `ticket-security.md`, `accepted-risk.md` and
  `release-record.md` next to them. Paste the rules block into `{{RULES_FILE}}`.
- Copy `scan_gate.py`, `deps_check.py` and `build_gate.py` to `{{SCRIPTS_DIR}}` (keep the three together; `get_tools.py` stays in the kit) and run each with `--selftest`; show the output.
- Copy `templates/scan-gate.json` to the project root and fill it. `off` and `accepted` need the user's own
  reason; `accepted` starts with one finding in this kit's own script, explained there. Show the user the packages
  already in use and put the ones they agree to in `approved_dependencies`.
- Copy `templates/pre-commit` to `.githooks/pre-commit`, filled, and run `git config core.hooksPath .githooks`. An existing
  hook setup stays: add the gate line to it instead. Add `.githooks/* text eol=lf` to `.gitattributes`: with Windows
  line endings the hook breaks. On Linux and macOS make the file executable.
- Copy `templates/security-ci.yml` to the host's CI folder, filled, and tell the user the exact clicks to make it a
  required check. Another host than GitHub: same steps, its own format.
- Copy `agents/security-reviewer.md` to the project's agents folder.
- To stop an agent from skipping or editing the gate, add `command_guard.py` from `vibe-coding-kit`.

Audit part:
- Copy `skill/security-audit/` to `{{SKILL_HOME}}/security-audit` unchanged, with its `LICENSE` and `SOURCE.md`.
- Validators: from the skill folder run `node --test validate-findings.test.cjs validate-coverage-ledger.test.cjs`
  and show the pass / fail / skipped counts. On native Windows the file-protection tests fail by design; say so and
  name the fix (a Linux layer) instead of calling the install done.
- Save `templates/audit-scope.md` filled with the Phase 1 answers next to `{{OUTPUT_DIR}}`; no placeholder left.
- Add the line to `{{RULES_FILE}}`.
- Failure library: one case that a full audit is not started from a plain security question (rule 1). Stop.

## Phase 4 - Prove
Build-time part, on a throwaway branch or copy, with the output shown each time:
- Plant one mistake the scanners know (a query built by joining text) and commit: it must block. Remove it: it must pass.
- Hide one scanner from the path and commit: it must say DID NOT RUN and block.
- Add an invented package name: it must block.
- If the app already has two kinds of users, run the two-user test once and break the rule once.
- Report each line as ran and passed, failed, or did not run.

Audit part:
- Run one guidance-mode review on a small, real part of `{{TARGET_REPO}}` the user picks (for example, sign-in or
  one permission rule). Show the answer: each lead with principal, resource, outcome and verdict (rules 3-5).
- Confirm nothing was written into the repository and no target code ran outside `{{SANDBOX}}`.
- Hand the user the next step: when to run the first full audit and with what budget. Stop.
