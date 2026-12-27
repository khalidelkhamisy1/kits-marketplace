---
name: ship-gate
description: Final check before a version is delivered, published or installed for a customer. Checks the built and installed copy, not only the source, and fills a release record where any check that failed or did not run stops the release. Use when the user says the app is ready, wants to deliver, release or deploy it, or asks whether it is safe to ship. Not for an ordinary commit.
---

# Ship gate

Work on the copy people will receive, built from a clean checkout of the commit being released. Use the scripts and the
`release-record.md` template of `security-audit-kit`. If that kit is missing, stop and offer to install it.

Run each line, keep its output, and mark it **ran and passed**, **failed** or **did not run**.

| # | Check | How |
|---|---|---|
| 1 | Nothing uncommitted, all tickets of this version closed | `git status`, the tracker |
| 2 | All tests | the project's test command |
| 3 | Whole project scanned | `scan_gate.py --all --base <last released tag>`; first release: without `--base`, so every package is checked |
| 4 | The built folder holds no private file or key | `build_gate.py <build folder> --record <file>` |
| 5 | The installed copy is that build | install it in a clean place, `build_gate.py <installed folder> --compare <file>` |
| 6 | One user cannot reach another's data | the two-user test on the running copy, with its real access rules |
| 7 | A backup can be restored | restore into an empty place and open one real record |
| 8 | The owner's checks | the user does each ticket's owner check on the installed copy and says what they saw |
| 9 | Accepted risks | each one explained in plain words, with a person's name and a date to look again |
| 10 | Audit | first release, or a change to access, money or secrets: `security-audit-kit:security-audit` |
| 11 | Security review | every finding of `security-axis` in this version is answered |
| 12 | Back-end map, when data is stored | this kit's `map_check.py <map> --final`: every rule and action built, none only planned |
| 13 | System map | this kit's `system_check.py <map> --final`: every decision answered, no guess left. Then show the backup, the alert and the spending limit working: a copy from the last run, a test alert that arrived, the limit on the provider's screen. An app that skipped the page: does not apply, with the line from the rules file |

A line that truly does not apply (no stored data, so nothing to restore) is written as "does not apply" with the reason,
and the user agrees to it.

## Result
- Decide from exit codes and the user's own words, never from a summary.
- One "failed" or "did not run": **not ready**. Say what is missing and the next step. Do not soften it.
- All passed: fill the release record, show it, and ask the user for the release itself. Publishing, pushing and
  deploying are theirs to approve.
