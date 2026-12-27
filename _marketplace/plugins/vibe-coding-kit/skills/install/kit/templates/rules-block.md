<!-- TEMPLATE: fill, then add to the project's rules file. Whole rules file stays under 100 lines. -->
## Build flow
- Commands: run `{{RUN_COMMAND}}`; all tests `{{TEST_COMMAND}}`; one file `{{TEST_ONE_COMMAND}}`; types `{{TYPECHECK_COMMAND}}`.
- While building, run the tests nearest to the change; all tests once before the commit.
- Lanes: light only when it fits in one sentence and touches no sign-in, access, personal data, money, secrets, user
  files, network, new package or the database's tables. Otherwise the full flow (`vibe-coding-kit:secure-flow`). In doubt, full.
- Call these skills by full name, `vibe-coding-kit:<skill>`.
- Interview and spec: cover who may see what (`{{ACCESS_MATRIX_PATH}}`), secrets, money, where it runs. Security tests go
  under Testing Decisions.
- Whole app: `{{SYSTEM_MAP_PATH}}` holds the decisions for the app as a whole. A new app, outside service, group of users or type
  of data starts with `vibe-coding-kit:system-design`; check it with `python {{SCRIPTS_DIR}}/system_check.py {{SYSTEM_MAP_PATH}}`.
  No page when this file says `System map: skipped, because ...`. Add no cache, queue, second server or similar part without its row there.
- A fourth piece of code with the same shape: `vibe-coding-kit:code-generator` first. Generated files are never edited by hand.
- Data: `{{BACKEND_MAP_PATH}}` names the one home of each rule. Read it before writing a rule or a write; a new kind of
  record, rule, write or table change starts with `vibe-coding-kit:backend-map`. Before the commit run
  `python {{SCRIPTS_DIR}}/map_check.py {{BACKEND_MAP_PATH}}`.
- Every ticket: `Security:` with `Security test:`, or `Security: none, because ...`; and `Owner check:` written in
  {{OWNER_LANGUAGE}} for {{OWNER}}. Run `python {{SCRIPTS_DIR}}/ticket_check.py <ticket>` before building.
- At most {{MAX_BUILDERS}} building agent(s) at a time. Make its work folder from the integration branch.
- Reviewer briefs always say: read only, start no agents, call no skills. One review pass; only correctness, security or a
  gap against the spec blocks. Then `vibe-coding-kit:security-axis` when the ticket has a security condition.
- Close a ticket after its findings are answered and {{OWNER}} did the owner check.
- "Done" names the command that ran and its result. "Did not run" is a failure.
- Prototypes never touch real data or keys.
- A command the guard blocks is run by a person or not at all. Never look for another way to run it.
