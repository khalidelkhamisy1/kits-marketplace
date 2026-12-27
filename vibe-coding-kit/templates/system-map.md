<!-- TEMPLATE: save as {{SYSTEM_MAP_PATH}}. One page. system_check.py reads both tables; keep the names in backticks.
Every answer is a plain sentence in the user's language, or "does not apply, because ...". An answer the agent filled in by itself ends
with (guess) until the person confirms it. These stay in English, the check looks for them: headings, names in backticks,
"does not apply, because", (guess), None. The first three rows only point to the file that holds the answer; write it here only when that file does not exist. -->
# System map: {{PROJECT_NAME}}

## Decisions
| Decision | Answer |
|---|---|
| `access` who may see and change what | {{path of the access matrix, in backticks}} |
| `secrets` keys and paid services | {{path of the risk register, in backticks}} |
| `twice` the same action arrives twice, or two people act at once | {{path of the back-end map, in backticks}} |
| `test-data` trying things out never touches real records | {{how the two are kept apart}} |
| `way-back` a new version turns out bad | {{how the previous one returns, and what happens to records made since}} |
| `backup` the records are gone | {{how much may be lost, how long it may be down, where the copy lives}} |
| `outside-down` a service we depend on is slow or down | {{per service: wait how long, then what the user sees}} |
| `cost-limit` the most it may cost in a month | {{amount, where the limit is set, whether it stops the spending or only warns}} |
| `alert` who learns that it broke, and how | {{person and channel}} |
| `busiest` the busiest moment | {{people at once and files, next to the limits of the chosen hosting plan}} |

## Parts added
Only parts beyond one app and one database. No such part: write None. in place of the table.

| Part | Signal | Cheaper step first | New problem, and the answer to it |
|---|---|---|---|
| {{part}} | {{what was measured or is known, not what might happen}} | {{what was tried or why it is not enough}} | {{problem and answer}} |
