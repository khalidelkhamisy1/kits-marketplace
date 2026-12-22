# Access matrix: {{PROJECT_NAME}}
<!-- TEMPLATE: one row per role and kind of record. Empty means refused. -->

| Role | Record | Read | Change | Delete | Test that proves the refusal |
|---|---|---|---|---|---|
| visitor | invoice | | | | visitor gets a refusal for all three |
| customer | own invoice | yes | | | |
| customer | another customer's invoice | | | | user B is refused user A's invoice: read, change, delete |

## The two-user test, for every kind of record
1. User A creates a record.
2. User B, signed in, asks for that record by its id: read, change, delete. Each one is refused.
3. The same without signing in: refused.
4. User A can still read it, and it is unchanged.
5. Remove the access rule once: the test must go red. Put it back.

Run it against the running app with its real access rules, not against a mock. Where the database has its own test tool for
row rules, use it as well.
