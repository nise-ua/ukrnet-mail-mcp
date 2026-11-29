# 22 — Report recent-mail scope accurately

**Status:** resolved

**Blocked by:** None

An inbox check described nine results as “from the past week” and treated the highest UID as the newest by time. Ticket 14 already exposes the applied interval and documents the ordering.

- [x] Guide callers to describe the applied receipt-date window accurately and distinguish descending UID from chronological order.
- [x] Check existing coverage for an explicit date window near midnight and add a regression test in the existing CI suite if that case is missing.

## Comments

- 2026-11-28: Filed from the inbox-check retrospective.
- 2026-11-28: Added explicit scope metadata and caller guidance, plus an MCP-boundary regression for an explicit date window immediately before UTC midnight.
