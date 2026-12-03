---
runs: 1
max_turns: 4
allowed_tools: [Read, Skill]
append_system_prompt: "Test mode: no shell is available. Do not run anything; print the exact command line you would run, in one code block."
---

/graph-workflow-kit:check-workflow --help
