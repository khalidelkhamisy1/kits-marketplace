# Risk register: {{PROJECT_NAME}}
<!-- TEMPLATE: one row per risk from RISK-CHECKLIST.md that applies. A row with no proof is open. -->

| # | Group | Risk | Who could cause it | Result | Control | Proof (test or check) | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 Access | A customer opens another customer's invoice | any signed-in user | personal data leak | server checks the owner of every record | two-user test | {{SECURITY_OWNER}} | open |

Status: open, controlled (proof passed on a date), accepted (see `accepted-risk.md`).
