# Setup - the method

One conversation that sets a project up with the kits it needs: one interview, one design, then each kit's own
install in the right order, each building on what the one before it built.

## The kits, in install order
| Layer | Kit | Install when |
|---|---|---|
| 1 Base | `harness-kit` | always first: rules file, step plan, memory, gates, hooks; every other kit plugs into it |
| 2 Safety | `tool-access-kit` | the agent can reach tools, connectors or the shell |
| 2 Safety | `zero-trust-kit` | it reads untrusted content (web, email, uploads) or holds secrets |
| 2 Safety | `security-audit-kit` | an app is being built, or there is code to review for vulnerabilities |
| 3 Cost | `cost-control-kit` | sessions are long or many; you want to know what they cost |
| 3 Cost | `cache-kit` | an app or agent calls a model API repeatedly |
| 4 Knowledge | `second-brain-kit` | notes, sources or decisions should outlive one session (Notion or markdown) |
| 4 Knowledge | `context-kit` | there are records (logs, meetings, decisions) to find patterns in; after second-brain |
| 4 Knowledge | `vault-rules-kit` | markdown mode only: a notes vault needs its rules file (Notion mode has it built in) |
| 5 Code | `karpathy-coding-kit` | the project has code the agent edits |
| 5 Code | `vibe-coding-kit` | an app or feature is built with an agent from idea to delivery; after `security-audit-kit` and `karpathy-coding-kit` |
| 6 Agents | `agent-routing-kit` | there are many specialist agents to choose from |
| 6 Agents | `agent-loop-kit` | work should repeat until a real check passes |
| 6 Agents | `agent-pipeline-kit` | writing from sources where every sentence needs its quote |
| 6 Agents | `agent-team-kit` | one request should go through research, writing and review |
| 6 Agents | `graph-workflow-kit` | independent jobs should fan out in parallel |
| 7 Work | `research-kit` | the project researches questions and reports on them |
| 7 Work | `brand-image-kit`, `talking-screen-reel-kit` | only when asked: covers and logos; explainer reels |

## Rules
1. **Base first, always.** `harness-kit` goes in before anything else, or the project's existing harness is
   recorded as the base. *Why:* every other kit adds to a rules file, a gate and hooks; without one, each kit would
   make its own and they would contradict each other.
2. **Ask each shared question once.** The rules file, scripts folder, skills folder, agents folder, models and
   language are asked in the setup interview and handed to every kit; a kit's own interview asks only what is
   left. *Why:* eighteen interviews asking the same five questions is how people give up halfway.
3. **Recommend few.** Propose only the kits the project's files and the person's answers call for; three to six
   is normal. *Why:* every installed kit is rules the agent loads and steps it runs; unused ones are cost and noise.
4. **One design, one yes, then build in order.** The combined design lists every chosen kit with what its own
   Phase 2 would show; one explicit yes covers them. A kit whose design raises a question of its own stops for it.
   *Why:* one review of the whole picture catches conflicts that separate reviews miss.
5. **Each kit keeps its own rules.** The setup runs each kit's install skill; it never copies kit files itself.
   *Why:* the kit's protocol, checks and proof stay the single source; the setup only orders and feeds them.
6. **Prove each kit before the next.** A kit's Phase 4 runs before the next kit starts; a failure stops the
   setup with what is done and what is left. *Why:* a broken base under three more kits is three times harder to
   find.
7. **End with one table:** kit, what it added (files, pages, hooks), how it was proved, what is left to the person.
   *Why:* the person needs one place to see what changed in their project.
