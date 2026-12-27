---
name: secure-flow
description: Guides building an app or feature with an AI agent from idea to delivery, with security in every step, and says which skill to type next. Use when the user wants to start an app, add or change a feature, or asks what the next step is in a project that uses vibe-coding-kit. Not for a question about existing code or a one-off script.
---

# Secure flow

Guide the user through the original skills and add the security step at each stage. Speak the user's language, in plain
words. Find the stage from what already exists (glossary, spec, tickets, commits); do not restart finished stages.

Skills marked **typed** can only be started by the user. Give them the exact line to type and stop there.

## 1. Name the request
- A vague request has several readings: list them with what each would cost, and let the user pick.
- "Fix X" is not work yet. Name the fault: what was done, what happened, what should have happened.

## 2. Pick the lane
**Light** only when the change fits in one sentence and touches none of: sign-in, access, personal data, money, secrets,
files from users, the network, a new package, the database's tables. Everything else is **full**. In doubt, full. Say which lane and why.

Light: failing test that shows the fault, smallest fix in the rule's one home (see the back-end map), commit through the scan gate, the user's check on screen. Done.

## 3. Full lane
| Stage | The user types | Add |
|---|---|---|
| Interview | `/vibe-coding-kit:grill-with-docs` | Ask who may read, change and delete each kind of record; which secrets and paid services; where it runs. Fill the access matrix and risk register |
| System | nothing, you start it | New app, or a change adds an outside service, a new group of users or a new type of data: `vibe-coding-kit:system-design`. It points at the matrix and the register and asks only what they do not answer |
| Back end | nothing, you start it | App stores data: `vibe-coding-kit:backend-map` before the spec, and again when a change adds a kind of record, a rule, a write or a table change |
| Spec | `/vibe-coding-kit:to-spec` | Under Further Notes link the risk register, under Implementation Decisions the system map and the back-end map; their tests go under Testing Decisions. Under Testing Decisions list the refusals to test with two users |
| Tickets | `/vibe-coding-kit:to-tickets` | On each ticket the three lines below, then run `ticket_check.py`; fix until it passes |
| Build | `/vibe-coding-kit:implement <ticket>` | One ticket, one fresh session. A new package is named to the user first. The scan gate runs on commit. Before a fourth piece of the same shape: `vibe-coding-kit:code-generator` |
| Review | runs inside the build | Then use `vibe-coding-kit:security-axis` when the ticket has a security condition or a new package |
| On screen | the user does it | Read them the ticket's owner check and wait for what they saw |
| Deliver | ask for `vibe-coding-kit:pr`, then `vibe-coding-kit:ship-gate` | |
| After | `/vibe-coding-kit:retro` | A mistake that was fixed becomes a test or a check |

Ticket lines:
```
**Security:** <one exact condition>          or  **Security: none, because** <reason>
**Security test:** <the test that fails when the condition is broken>
**Owner check:** do <this> on screen, expect <that>    or  **Owner check: none, because** <reason>
```

## Always
- "Done" names the command that ran and its result. "Did not run" is a failure; say it in those words.
- Simplest working step first. That never removes a check on input, an access check or a scan.
- A blocked command or commit is explained in plain words. Never look for a way around it.
- Close a ticket after its review findings are answered and the user's check passed.
- `security-audit-kit` missing? Say which steps are lost (scan gate, matrix, reviewer) and offer to install it.
