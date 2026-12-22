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

## This project
<!-- TEMPLATE: add rules that surprised someone here. Delete the ones a tool already enforces. -->
