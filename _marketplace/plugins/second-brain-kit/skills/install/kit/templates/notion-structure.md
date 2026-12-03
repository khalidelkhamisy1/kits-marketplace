<!-- TEMPLATE: what Phase 3 creates in Notion through the Notion connector, after the yes. Fill {{BRAIN_NAME}}. -->
# Notion structure (Notion mode)

Create, in the user's Private section unless they name a teamspace:

1. A page **{{BRAIN_NAME}}** (default "Second Brain") with one short paragraph: what it is, that the AI writes it,
   and that sources stay as files in the project (`{{RAW_DIR}}`).
2. Inside it, one database **Wiki** (one database keeps the lint, the links and the orphan check simple):

| Property | Type | Values / rule |
|---|---|---|
| Name | title | what the page is about, never "Note 12" |
| Type | select | Topic, Person, Project, Decision, Meeting, Hub |
| Sources | text | `{{RAW_DIR}}/<file>` paths, comma separated; empty only on Hub pages |
| Updated | date | the day the page last changed from a source |
| Status | select | Current, Draft, Stale (lint marks Stale candidates; a person confirms) |

3. Views on Wiki: **All** (table, sorted by Updated), **People**, **Projects**, **Decisions** (filtered by Type),
   **Stale** (Status = Stale). Views replace the markdown index page.
4. One Hub page in Wiki named **Index** that mentions every top-level Topic page, so the orphan check has a root.

Page body conventions (they are what `notion_lint.py` reads):
- Links between wiki pages are @-mentions of the other page, never pasted URLs.
- Every hard claim gets a quote block: `"exact text" - {{RAW_DIR}}/<file>`.
- No "TODO" left in a page; an open question goes to the hot cache.

Checker access (optional, for the no-model lint): the user creates an internal integration at
notion.so/profile/integrations, shares the Wiki database with it, and sets `NOTION_TOKEN` and `NOTION_DB` as
environment variables (never in a file). Without them, say that the Notion lint did not run.
