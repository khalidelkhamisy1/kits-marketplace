# Wiring the gate in Google Antigravity

Rules file: `AGENTS.md` (from `templates/rules-file.md`). Hooks: `.agents/hooks.json` in the project.
The app documents its hook format in its built-in customizations guide: read it before wiring, names change.

**The scripts from this kit cannot be registered as they are.** Antigravity sends another event shape, wants JSON on
stdout, and a non-zero exit code or any other output lets the call through. Write one small `harness/adapter.py`
that reads the event, calls the kit script with the fields that script expects, and prints the answer below.

| Event | What arrives | What to print |
|---|---|---|
| `SessionStart` | `conversationId`, `workspacePaths`, `cwd` | `{"injectSteps": [{"systemMessage": {"systemMessage": "<brief>"}}]}` |
| `PreToolUse` | `toolCall.name`, `toolCall.args` | `{"decision": "allow"}`, `"deny"`, `"ask"` or `"force_ask"`, with a `"reason"` |
| `PostToolUse` | the same, plus `error` when the tool failed | `{}`, or `{"overwriteResult": "Done. <gate findings>"}` |
| `PreInvocation` | `invocationNum` (0 = the user just wrote), `lastUserInput` | as `SessionStart`; stay silent when it is not 0 |
| `Stop` | `terminationReason`, `continuationActive` | `{}`, or `{"decision": "continue", "reason": "<findings>"}` |

1. File tools are `write_file` and `edit_file`, the shell is `run_command`. Log one event of each to a file first and
   take the argument names from it.
2. `PreToolUse` and `PostToolUse` need a `matcher` and an inner `hooks` list; the other events take the handlers
   directly. Commands run in the folder that holds `hooks.json`, so paths are relative to `.agents/`.
3. Gate after an edit: `PostToolUse` on `write_file|edit_file` runs `hook.py`; its findings go into `overwriteResult`.
   That text replaces the tool's own result, which the hook does not receive: print `{}` when there are no findings.
   Gate at the end: `Stop` runs the gate on the files edited in this chat. Do not continue again when
   `continuationActive` is true and the findings are the same.
4. Session start: run `session_start.py --plain` and put its text in the brief.
5. A guard fails open: a crash or a timeout lets the call through. Catch every error in the adapter and print `deny`,
   and tell the user that a timeout still passes.
6. RULE 1: a `PreToolUse` hook on the sub-agent tool that answers `force_ask`, if the user chose approval.
   Plain `ask` stops asking after one "Always allow".
7. Prove it in the app with a new chat: a planted bad edit shows the findings, and a closed path is refused.
