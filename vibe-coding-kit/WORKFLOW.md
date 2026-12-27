# Workflow Rules

The original skills do the engineering. These rules add what they leave open: security, limits and the owner's own check.
They live in the project's rules file and standards file, which the skills already read, so no original file is changed.

## The flow
| Step | Who starts it | Skill | What we add |
|---|---|---|---|
| Where am I? | you type it | `ask-matt` | |
| Set up once | you type it | `setup-matt-pocock-skills` | |
| Interview | you type it | `grill-with-docs` | who may see what, secrets, money, where it runs |
| System | the agent, once per app and when it gains an outside service, user group or type of data | `system-design` | the decisions nobody mentioned, and the parts not to add yet |
| Back end | the agent, when data is stored | `backend-map` | one home per rule, what the database refuses, sent twice, two at once |
| Very large project | you type it | `wayfinder` | |
| Spec | you type it | `to-spec` | link to the risk register, the system map and the back-end map; security tests under Testing Decisions |
| Tickets | you type it | `to-tickets` | `Security:` and `Owner check:` lines, then `ticket_check.py` |
| Build | you type it | `implement`, or `implement-spec` for all tickets | scan gate on every commit, `map_check.py` when data is stored; `code-generator` before a fourth copy |
| Review | runs in the build | `code-review` | `security-axis`, a third report |
| You try it | you | | the ticket's owner check, on screen |
| Deliver | you ask | `pr`, then `ship-gate` | |
| After | you type it | `retro` | a fixed mistake becomes a check |

`secure-flow` walks through this and says what to type next.

## Two lanes
| Lane | When | Steps |
|---|---|---|
| **Light** | the change or fault fits in one sentence **and** touches none of: sign-in, access, personal data, money, secrets, files from users, the network, a new package, the database's tables | name the fault, failing test, fix, gate, owner's check |
| **Full** | everything else, however small | the whole flow |

In doubt, full. The commit gate runs in both.

## Rules
1. **Risk picks the lane, not size.** *Why:* one changed line in sign-in can open every account.
2. **"Done" names the command that ran and its result.** *Why:* agents report success they did not check.
3. **"Did not run" is a failure.** *Why:* a check that never started looks exactly like one that passed.
4. **Every ticket has a security line and an owner check, or a written reason for none.** *Why:* what is not in the ticket
   is neither built nor reviewed.
5. **The owner tries each feature on screen.** *Why:* tests written by the agent share the agent's misunderstanding.
   The owner checks behaviour, data in the right place, a second account being refused and the spend ceiling. Code,
   scans and design are for scripts and reviewers. A risk is explained in plain words before anyone accepts it.
6. **One building agent at a time by default**, also inside `implement-spec`. *Why:* code nobody has reviewed piles up
   faster than it can be read. The number is our judgement; the interview may raise it.
7. **One review pass.** A finding blocks for correctness, security or a gap against the spec; the rest is a note.
   *Why:* repeated reviews keep finding taste.
8. **Reviewers start fresh, get no explanation from the writer, start no agents and call no skills.** *Why:* the writer's
   story hides the writer's mistake, and a reviewer that calls the review again never ends.
9. **A ticket closes when its review findings are answered and its owner check passed.** *Why:* the build skill commits
   but does not say when a ticket is finished.
10. **"Fix X" is not a ticket until the fault is named and shown by a failing test.** *Why:* otherwise the fix is a guess.
11. **Simplest working step first. Simplicity never removes a check on input, an access check or a scan.** *Why:* those
    are part of the request, even when nobody wrote them.
12. **A prototype never touches real data or keys, and is thrown away.** *Why:* it skips error handling on purpose.
13. **A security fault also gets a permanent test.** *Why:* it was easy to make once.
14. **Use the full name, `vibe-coding-kit:<skill>`.** *Why:* `code-review` is also a built-in command, and an older copy
    of a skill may be installed on the machine.
15. **The command guard is a guardrail, not isolation.** It reads commands, not the scripts an agent writes and runs.
    *Why:* real isolation is a container, a virtual machine (on Windows also WSL2) or a separate account, and keys the
    agent never holds.
16. **Rules file under 100 lines: commands and rules that are not obvious.** *Why:* long files cost more on every turn and
    are not followed better.
17. **One home per rule, decided on the server side, written in the back-end map.** *Why:* an agent that does not find the
    rule writes it again, and the copies drift apart. The reviewer gets the map, because a diff does not show the old copy.
18. **The database refuses what it can, and a write carries its own condition.** *Why:* checks in the code are skipped by
    the next script, and two people at once both pass a check that was made before the write.
19. **The agent names what a request leaves out, and marks its own guess as a guess.** *Why:* the user cannot ask about what
    they do not know exists, and a gap that was filled silently looks like a decision.
20. **Start with one app and one database. A cache, a queue or a second server needs a written signal.** *Why:* each part
    brings a new way to fail and a bill, and the person who has to live with it may not be able to repair it.
21. **Pieces that look alike become one shared piece with a table; generated files come last.** *Why:* what has no copies
    cannot drift.

`system-design` and `code-generator` rest on published incidents, studies and engineering judgement. We found no study that
shows such a step prevents failures, and they have not been tried on a real project yet: tell us what they missed.

## Known friction
- `implement-spec` tells an agent to reset its work folder onto the integration branch. The guard blocks a hard reset.
  Create the work folder from the right branch: `git worktree add -b <ticket> <folder> <integration-branch>`. If one
  started from the wrong place, make a new one.
- The guard also blocks deleting branches; a person cleans up old ones.
- The original build and delivery skills never ask before a push. The guard does.
