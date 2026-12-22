# Security Audit Kit
Security while an AI agent builds the app, then an audit before delivery: questions before code, a scan gate on every commit, a read-only reviewer, a check of the installed build. The audit is the open-source `security-audit` skill (MIT).
1. Give your AI `START-HERE.md` and answer the interview.
2. Approve the design: which scanners, which rules, where the gate runs.
3. Let it build, and watch the gate block a planted mistake.

| File | What |
|---|---|
| `BUILD-SECURITY.md`, `RISK-CHECKLIST.md` | build-time rules with reasons; ten risk groups |
| `AGENTS-BY-STAGE.md`, `TOOLS-BY-STAGE.md` | which agent and program, when, and what to do without it |
| `scripts/`, `templates/` | commit, dependency and build gates; register, access matrix, ticket block, server check |
| `agents/security-reviewer.md` | the one required reviewer |
| `AUDIT-RULES.md`, `skill/security-audit/` | the audit: 14 rules, and the skill as published |
