# Agents by Stage

**Required: one.** The kit's own read-only `security-reviewer`, at the end of each feature and before delivery.

The agents below are optional and must already be installed by the user. Only their names are used here; their texts are
not part of this kit. Call one when its stage applies, inside the project's agent budget (`cost-control-kit`). More
reviewers have not been shown to find more. None installed: the required reviewer plus `RISK-CHECKLIST.md` cover the stage.

| Stage | Agent | Role | Call it when |
|---|---|---|---|
| Design | `Security Architect` | trust boundaries and where the risk sits | the app has users, money or a server |
| Design | `Identity & Access Engineer` | sign-in, permissions, licensing | there are accounts or licences |
| Design | `Master Plan Architect` | attacks the plan before code | the plan is large or hard to undo |
| Design | `SRE` | failure scenarios | something must stay up |
| Each feature | `Application Security Engineer` | code and input review | untrusted input reaches code |
| Each feature | `AI-Generated Code Security Auditor` | typical flaws of agent-written code | the agent wrote most of the feature |
| Keys touched | `Secrets & Credential Hygiene Engineer` | storing and replacing keys | a key is added, moved or leaked |
| Server and deploy | `security-engineer` | server settings and backups | anything is hosted |
| Windows apps | `Desktop App Engineer` | install and update | there is an installer |
| Windows scripts | `powershell-security-hardening` | script review | the product ships scripts |
| Before delivery | `Penetration Tester` | tests our own build, with its owner's permission | the audit left open questions |
| Before delivery | `security-auditor` | second opinion on the findings | a finding is disputed |
| Before delivery | `ponder-auditor` | last full review | a first public release |

Optional before delivery: one more review by a different model. It finds partly different mistakes.

Every reviewer gets the diff, the ticket's condition and the access matrix, not the writer's explanation, and is told not
to start other agents.
