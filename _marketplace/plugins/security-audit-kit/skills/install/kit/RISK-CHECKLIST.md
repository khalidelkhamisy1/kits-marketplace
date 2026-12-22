# Risk Checklist: ten groups

Go through all ten before code, and again before delivery. Each risk that applies goes into the risk register. Defensive
wording only; no ready attack text.

| # | What goes wrong | Safe design | How to check |
|---|---|---|---|
| 1 | **Secrets** in the app or project folder, or one key shared by all customers | Keys stay on a server or in the system's key store; one key per customer, replaceable | `scan_gate.py`, then `build_gate.py` on the built folder |
| 2 | **Local server** that serves project files or answers any website | Listen on this machine only, serve one named folder, check origin and a per-start token | Ask for a file outside the folder and call it from another origin: both refused |
| 3 | **Licences and activation** that can be copied or forged, work after being revoked, or allow unlimited attempts | Signed licence tied to a device, server check with an expiry, attempt limit | Copy to a second machine, revoke, repeat wrong codes: all refused |
| 4 | **Access control**: one user reaches another's records, a role the client can edit, a public storage bucket, row rules missing or too open | Deny by default, check on the server for every record, roles set only on the server | Two-user test on the running app: read, change, delete are refused; the owner still can. "A policy exists" is not proof |
| 5 | **Install folder** that other users of the machine can write to | Install where only an administrator writes; user data in the user's own folder | List the folder's permissions on an installed copy, from a normal account |
| 6 | **Shipped build** that differs from the reviewed code, or has no update path | Record hashes of the reviewed build; signed updates | `build_gate.py --record`, then `--compare` on an installed copy |
| 7 | **AI features** with no money ceiling, or that obey text written by a stranger | One paid-call point with a ceiling; model output is never run or trusted as an order | Reach the ceiling in a test; feed a document with an embedded instruction and see it ignored |
| 8 | **Personal data** kept or sent without need; packages not pinned | Collect less, delete on a date, pin versions with a lock file | Follow one record from entry to deletion; `osv-scanner` through the gate |
| 9 | **The coding agent and its checks**: outside text taken as orders, production credentials in the session, destructive commands, gates edited, skipped or passed without running | Rules 10 to 16 in `BUILD-SECURITY.md`; a required server check | Remove a scanner and commit: it must block. Try to skip the hook: it must block |
| 10 | **Injection**, SQL included: untrusted input reaching a query, shell command, file path, template, page or log | Parameterised queries, allowlists, output encoding for the place it lands | `semgrep` through the gate, plus a test with special characters that must be stored and shown as plain text |
