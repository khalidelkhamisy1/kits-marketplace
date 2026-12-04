# Loop Spec (LOOPS 6a)

Fill one block per line. A block you cannot fill means the loop is not ready (LOOPS 6); run it by hand first (LOOPS 11).

```yaml
name: [short_name]
trigger: [what starts a run: a schedule, an event, a command]
goal: [a condition a script can check, e.g. "no open item without an owner"]
actions: [the only tools this loop may call]
verify: [the command or checker that decides the goal; never the loop's own judgement]   # {{CHECK_COMMAND}}
memory: [file the loop reads at the start of each pass and appends to at the end]        # {{HANDOFF_FILE}}
max_iterations: [cap]                                                                     # {{MAX_TRIES}}
no_progress: stop when the failure count is unchanged for 2 passes or an edit repeats
human_gate: [which actions wait for a person, or "none: <why none is needed>"]
log: loop | [name] | kept|discarded | [note]                                              # {{LOG_DIR}}
```

| Block | What it settles | Sign it is wrong |
|---|---|---|
| Trigger | what starts the run | a person still pastes the prompt |
| Goal | the condition that ends it | the loop says done while the check fails |
| Actions | which tools it can reach | it cannot touch the system it must change |
| Verify | how progress is checked | it spirals, or stops after one small change |
| Memory | what carries between passes | it re-reads the same files and redoes old edits |

| What you see | Loop-level fix |
|---|---|
| Runs indefinitely | cap plus the no-progress stop |
| Stops after touching one file | tighter goal, test-based verify |
| Busy on the wrong work | goal is vague: make it measurable |
| Same edit repeats in a cycle | memory or checkpoint missing |
