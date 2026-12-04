# Layer Diagnosis (PRINCIPLES 17, 26)

Four layers, each holding the next: the **harness** runs loops; each **loop** pass assembles **context**; the
context carries the **prompt**.

| Layer | Unit of work | What you build | Mandatory when |
|---|---|---|---|
| Prompt | one message | wording, format, examples, fallback ("no value in the source: say so") | always (baseline) |
| Context | one model call | what enters the window: rules file, retrieved lines, tool list, pruned history | the agent reads your data |
| Loop | one whole run | trigger, goal, actions, verify, memory, cap (`agent-loop-kit` LOOPS 6a) | autonomy longer than one turn |
| Harness | the running system | tool execution in a sandbox, retries, checkpoints, logs, permission lanes | a failure costs money, data or trust |

## Symptom -> layer -> first move

| What you see | Layer | First move |
|---|---|---|
| Misreads the instruction | Prompt | rewrite it; add one or two examples |
| Needs facts the prompt never had | Context | targeted read, rules file entry, retrieval |
| Drops constraints after a few turns | Context | pin constraints to the top; repeat them before the user message |
| Picks the wrong tool | Context | fewer tools for this task, sharper tool descriptions |
| Quality sinks after many turns | Context | summarize or prune the history; fresh session from a checkpoint |
| Never reaches the end | Loop | a verifiable end state and a check that can fail |
| Finishes, but the result is wrong | Loop | a tighter verify step |
| Repeats the same action | Loop | run memory plus a no-progress stop |
| Duplicate writes or sends | Harness | idempotent retries, checkpoints (PRINCIPLES 26) |
| A subprocess hangs | Harness | timeouts and a kill switch |
| Nobody can tell what happened | Harness | structured logs and traces per step, cost per step |

**Order:** across layers fix outside in; inside one layer fix bottom up. Ask "which layer is broken?" before
editing a prompt: the answer decides between one paragraph, the retrieval, the goal spec, or the retry path.
