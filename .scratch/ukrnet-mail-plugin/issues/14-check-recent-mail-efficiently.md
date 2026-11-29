# 14 — Check recent mail efficiently

**What to build:** Let a user ask an agent to check recent mail and receive a timely, accurately scoped summary without paging through years of older messages or fetching every header separately.

**Blocked by:** 02 — Find and inspect messages; 11 — Bound resource use and validate performance

**Status:** resolved

- [x] Support a bounded date interval and newest-first pagination for folder search. Define whether filtering uses message date or receipt date, the boundary and timezone semantics, and how a rolling interval is represented. Return the applied interval and folder so the agent can state the scope accurately.
- [x] Provide bounded batch access to compact headers (date, sender, subject, and full message reference), either in search results or through a separate tool. Preserve UIDVALIDITY checks, read-only behavior, output limits, and treatment of mailbox data as untrusted.
- [x] Make rate limits, incomplete results, continuation, and the authorization needed to start a new search after a budget is exhausted clear in tool descriptions and documentation. Preserve the resource budgets established in ticket 11; report unsupported provider capabilities and incomplete results honestly.
- [x] Test the public MCP workflow with controlled mail substitutes, including timezone and boundary cases, newest-first pagination, sparse mailboxes, stale references, batch limits, rate limits, and incomplete results. Verify that a recent-mail query does not traverse the old mailbox and does not change message flags.
- [x] Add a CI guardrail that runs the existing `python -m unittest discover -s tests` suite; document any setup needed to run it.

## Comments

Created from the November 26, 2026 session retrospective. A three-day inbox check required numerous searches and individual header reads, hit the search rate limit, and relied on UID probing. The tool lacked a date filter and did not expose the exact interval applied to the summary.

- 2026-11-28: Implemented by commit 037872e with subsequent working-tree changes. The six controlled recent-mail MCP tests passed on 2026-11-28; CI runs the offline suite.
