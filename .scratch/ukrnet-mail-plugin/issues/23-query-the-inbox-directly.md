# 23 — Query the inbox directly

**Status:** resolved

**Blocked by:** None

A routine UKR.NET inbox check retrieved both mail connectors’ tool definitions and listed folders before querying a known inbox. The discovery response was truncated after producing roughly 10,700 tokens.

- [x] Guide callers to select `check_recent_mail` and query `Inbox` directly when UKR.NET is already the intended mailbox.
- [x] Use folder discovery when a folder needs resolving or the direct query indicates a folder problem.

## Comments

- 2026-11-28: Filed from the inbox-check retrospective.
- 2026-11-28: Added MCP-level and README guidance to query `Inbox` with `check_recent_mail` directly when the target is known, reserving folder discovery for name resolution and folder errors. The workflow-guidance regression test covers the server instructions.
