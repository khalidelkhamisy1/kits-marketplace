<!-- TEMPLATE: save as CODING_STANDARDS.md; code-review reads it. Keep only rules a reviewer can check in a diff. -->
# Coding standards: {{PROJECT_NAME}}

## Security (hard rules)
1. Queries use parameters. No query, command or path is built by joining text that came from outside.
2. Every request that reads, changes or deletes a record checks on the server that this user may do it.
3. The role and the owner of a record are set on the server, never taken from the request.
4. Text from users or files is encoded for the place it is shown.
5. No key, password or personal data in code, logs, error messages or tests.
6. Input from outside has a size limit, counted while reading.
7. Paid calls go through one module that has a ceiling.
8. A new package was approved by a person and is pinned.
9. A test, gate or ignore list is not weakened to make a change pass.

## Code
10. Only lines the ticket needs are changed. No unrelated clean-up.
11. No option, layer or helper for a need the spec does not have.
12. An error is handled or passed on, never swallowed.
13. A test checks behaviour through the public interface and fails when that behaviour breaks.

## Back end
Search the whole repository, not only the diff: a second copy of an old rule is not visible in a diff.
14. A business rule has one home, named in `{{BACKEND_MAP_PATH}}`. A second copy, reworded or not, is a violation. A check
    repeated on the screen for comfort is not, and neither is a database constraint that backs the home.
15. Screens, scripts, imports, timers and payment messages change a record through the same module.
16. A write that depends on a value read earlier checks that value inside the write itself, or locks the row.
17. Writes that belong together share one transaction. No network call inside it.
18. An action that would do harm if it arrived twice has a unique key in the database and returns the first result, or is
    refused.
19. Required, unique, in-range and pointing-at-something are constraints in the database. Unique, range and
    reference constraints have a name.
20. A stored total or status has one writer. A copied price or name records what was true then, and the map says so.
21. Deleting a parent never deletes history such as payments.
22. Money is never a floating number. Moments are stored in UTC; future appointments as local time
    with the zone name.
23. A table change is a new numbered file; a file that already ran is not edited.
24. A list that can grow has a limit and a fixed order, and does not run one query per row.
25. A new kind of record, rule or write is in the map, with its test.

## Whole app
26. A part beyond one app and one database (cache, queue, second server, live copy) has a row in `{{SYSTEM_MAP_PATH}}`.
27. A sign-in or access check that breaks refuses. It never lets the request through.
28. A call to an outside service has a time limit and a limited number of repeats.
29. Code and tests that try things out never use the database or keys of the real app.
30. A generated file is changed through its pattern or table, and a test compares it with a fresh run.

## This project
<!-- TEMPLATE: add rules that surprised someone here. Delete the ones a tool already enforces. -->
