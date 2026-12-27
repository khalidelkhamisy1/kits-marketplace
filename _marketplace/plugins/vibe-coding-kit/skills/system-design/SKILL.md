---
name: system-design
description: Settles, before code, the decisions a new app needs and its owner did not think to mention - test data apart from real data, the way back from a bad version, what may be lost, what happens when an outside service is down, the most it may cost, who learns that it broke - and keeps out parts it does not need, such as a cache, a queue or a second server. Use once for a new app after the interview, when a change adds an outside service, a new group of users or a new type of data, or when the user asks whether the app will hold up or needs one of those parts. Not for an ordinary feature, a small fix, how records and rules are organized (backend-map), or a security review.
---

# System design

An app can work in the demo and fail with real people, because of a question nobody asked. The person may not know that the
question exists, and an agent easily fills the gap without saying so. Your job is to notice what the request leaves out.

The result is one page, the **system map**. Speak the user's language, in plain words, without the names of technical parts.

**Skip the page** when one person uses the app and it holds no personal data, no money, no outside service and no records they
would mind losing. The user agrees to it, and the rules file gets the line `System map: skipped, because ...`. When one of these
changes, come back here.

**The app exists already:** read the code and the hosting settings first and write what it does today. Then name the gaps,
worst harm first: money, access, lost data, then the rest. Change nothing until the user picks.

## 1. Point at what is already answered
Who may do what is in the access matrix, keys and paid services in the risk register, "sent twice" and "two at once" in the
back-end map. The page only names those files; do not ask again. One of them does not exist here: write the answer on the page.

`backend-map` comes after this page, so write the path of its map now if the app stores data; the check passes when both exist.

## 2. Ask what only the user knows
Skip what the interview or the risk register already answers, such as a spending ceiling, and copy the answer. At most these, in
one batch, with an example from their own work:

| Ask | It settles |
|---|---|
| Everything is gone and we bring back yesterday's copy. Is losing one day acceptable? How long may it be closed? | `backup` |
| Payment (or messages, or the AI) is down for an hour. Do we stop, or take the request and finish it later? | `outside-down` |
| What is the most this may cost in a month? When we reach it, stop or warn you? | `cost-limit` |
| It breaks at night. Who should know, and how do we reach them? | `alert` |
| When is it busiest, and how many people are on it then? Do they upload pictures or videos? | `busiest` |

"I don't know" is a normal answer: propose one, say what it means for them, and mark it `(guess)` until they say yes.

## 3. Decide the technical ones yourself
Tell the user each in one line. They need to know it, not to choose it.
- `test-data`: trying things out has its own database and its own keys. An agent never holds a key that can delete real records.
- `way-back`: the previous version can return in one step. A change to the tables says beforehand what happens to records
  made since; `backend-map` has the steps.
- **A sign-in or access check that breaks refuses.** It never lets people in. This has a test.
- **Every call to an outside service has a time limit.** Repeat it only a few times, with a growing pause, and only when a
  repeat cannot do harm.
- **Attempts are limited** at sign-in, sign-up and anything that costs money per call, from the first version.
- `cost-limit`: set at the provider where it offers one, and in the app for paid calls. Check in the provider's own pages whether
  its limit stops the spending or only sends a warning, tell the user which, and write it on the page.
- `backup`: made automatically, as often as the user's answer needs, uploaded files included, and stored where whoever can delete
  the database cannot delete the copy too.
- `alert`: sent by something outside the app, because an app that is down cannot report itself.
- `busiest`: look up the limits of the chosen hosting plan and write them next to the user's numbers. Do not recall them from
  memory. Many hosts already include file delivery close to the user, copies, or more servers.

## 4. Not now
Start with one app and one database. Do not add a part from this list yourself. Its row under "Parts added" first says what was
measured or is known to happen, never what might.

| Part | What it does | Comes back when | Try first | What it brings |
|---|---|---|---|---|
| Queue | keeps slow work for later | people wait for work that they do not need to see finished, or it must survive a restart | make the work faster; a table of pending jobs in the same database | the same job can arrive twice; needs a unique key |
| CDN | delivers files from near the user | large files, or users far away | smaller pictures; what the host includes | an old version keeps showing |
| Cache | keeps ready answers | the same read is slow, measured, after its query was improved | an index, a better query | outdated answers; one user may see another's |
| Load balancer | spreads visitors over servers | the largest reasonable server is full, or one server being down is not acceptable | a larger server | sign-ins and files must live outside the server |
| Auto scaling | adds and removes servers | load rises and falls strongly | a fixed size with room to spare | a bill that grows by itself; needs a ceiling |
| Replication | a second, live copy of the database | reading alone fills the database, or restoring takes longer than the user accepts | indexes, a larger database, a tested backup | the copy can be a moment behind; it copies mistakes too, so it is no backup |
| Sharding | splits the data over databases | the data or the writes no longer fit in the largest database | everything above | permanent complexity, hard to undo |

A queue can be right from the first version, for example for long reports or messages from a payment service. The rest rarely
are in a small app. This table is engineering judgement: no source gives a number of users at which a part becomes necessary.

## 5. Write the page
Fill `templates/system-map.md` of this kit (copied skills: the copy in the project's scripts folder) and save it at the path the
rules file names (default `docs/system-map.md`). Keep it to one page. Answer in
the user's language; the headings, the names in backticks, `does not apply, because`, `(guess)` and `None.` stay in English, because
the check looks for them.
- Read it to the user in plain words and ask what is wrong or missing. Remove `(guess)` only after their yes.
- In the spec, link the page under Implementation Decisions. Under Testing Decisions put the ones a test can show: the sign-in
  check that breaks, the outside service that does not answer, the limit on attempts.
- What has to be set up, such as the backup, the alert, the spending limit and the separate database, goes into the spec as work and
  gets a ticket with an owner check. An answer on the page changes nothing by itself.
- Run `system_check.py <map>` after `backend-map` and before the spec. The release runs it with `--final`, and then a remaining guess fails.

The check reads the page only. It cannot tell whether an answer is true, or whether a part was added in the code without a row.
Give the reviewer the page for that.
