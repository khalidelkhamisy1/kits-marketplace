---
name: backend-map
description: Organizes an app's back end before code is written - what records are kept, the one home of each business rule, what the database itself refuses, and what happens when an action is sent twice or by two people at once. Use when an app will store data, before the first table, when a change adds a kind of record, a rule, a write or a table change, or when the same rule is copied in several places of an existing app. Not for an app that stores nothing, for speeding up one query, or for security review.
---

# Back-end map

The result is one short file, the **map**, that says where each rule lives. The build follows it and the review compares
with it. Without it an agent writes the same rule again in the next screen, and the copies drift apart.

Speak the user's language. Ask facts about their work; the design decisions are yours, and you explain them in one line.
Use the words of `GLOSSARY.md`. Say "module", as `codebase-design` does. Who may do what stays in the access matrix.

## 1. Ask
Skip what the interview already answered. At most these, in one batch:

| Ask, in the user's own examples | It settles |
|---|---|
| What do you keep records of? | kinds of record |
| How many of one can belong to another, now and over time? | relations |
| What may never be there twice? How would you recognise it? | unique constraints |
| What must never happen, even by mistake? | rules |
| Two people press at the same moment, for example the last seat. What should happen? | guarded write |
| The button is pressed twice or the connection drops. May it happen twice? | request key |
| One action changes several things. Is half done ever acceptable? | transaction |
| A price or name changes later. What should old records show? | copy at the time, or link |
| Something is deleted. What must survive? | delete, archive or refuse |
| What changes records with nobody at the screen: payments, imports, timers? | other entry points |

## 2. Decide
1. **One home per rule.** One named function or one database constraint decides it. Everything else calls it.
2. **The server side decides.** A check on the screen is only comfort. When the screen talks straight to a hosted
   database, the server side is its access policies, constraints and database functions; there is no other.
3. **No side doors.** Screens, scripts, imports, timers and payment messages change a record through the same module.
4. **Three jobs, not three folders.** Taking the request in (its shape, who asks), deciding, and storing. A small app may
   decide and store in one function. Never add a module that only passes calls on.
5. **One home per fact.** A copy is right in two cases: it records what was true then (the price on an old invoice), or it
   is a stored total with one writer and a way to recompute it. Both are named in the map.
6. **The database refuses what it can:** missing, duplicate, out of range, pointing at nothing. A limit across rows
   ("at most 20 in a group") needs a guarded write as well.

Then read [DATABASE.md](DATABASE.md) for writes, engine traps and table changes.

## 3. Write the map
Fill `templates/backend-map.md` of this kit (copied skills: the copy in the project's scripts folder) and save it at the path the rules file names (default `docs/backend-map.md`).
- Only rules and actions that exist or are in this spec. It is not a copy of the table definitions.
- Give constraints a name, so the map can point at them.
- Every rule and action has a test. Before its code exists, write the names you will use and put `(planned)` after the
  rule or action. The ticket that builds it removes the word.
- Show the user the rules in plain words and ask whether each is true. They know the business; you do not.
- In the spec, link the map under Implementation Decisions, and list its tests under Testing Decisions.

Run `map_check.py <map>` before each commit. It fails when the name of a home or a test appears nowhere in the code, and
it skips planned rows; with `--final` a planned row fails too. It looks for names only. A name left in a comment or in an
old table change still counts as found, and it cannot tell whether the rule is enforced; the test does that.

## 4. An existing app that is already messy
No rewrite. Per action, worst harm first: money, access, lost data, then the rest.
1. Make a backup and restore it somewhere else.
2. Map what the code does today, writes first. Where two copies of a rule disagree, the user says which is right.
3. Write a test through the server for the right behaviour. It fails if the app is wrong today.
4. Move the rule to one home, point every caller there, and delete the other copies in the same change.
5. Before adding a constraint, find the rows that already break it and ask the user what to do with them.

## 5. At review
A diff shows only what changed, so a second copy of an old rule looks fine. Give the reviewer the map, and have them search
the whole repository for each rule and stored field the change touches. The Back end rules of `CODING_STANDARDS.md` say so.
