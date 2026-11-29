# 25 — Search with compound criteria and counts

**What to build:** Structured folder metadata/counts and a typed, bounded search combining useful IMAP-portable criteria.

**Priority:** P0

**Blocked by:** None

**Status:** resolved

- [x] Folder discovery returns encoded identifier, decoded display name, delimiter, validated special-use role, total count, and unread count; unavailable values remain distinct from zero.
- [x] Search can combine sender, recipient, subject/body text, seen state, flagged state, and inclusive/exclusive dates without accepting raw IMAP or Gmail query syntax.
- [x] Attachment presence, if included, is a bounded BODYSTRUCTURE post-filter with explicit incomplete-result semantics rather than an unsupported server-search promise.
- [x] Pagination, UID/UIDVALIDITY references, injection resistance, Unicode handling, resource limits, and read-only behavior have MCP-boundary tests.

## Comments

Live validation confirmed LIST-STATUS and STATUS counts on UKR.NET. Gmail's full search language is deliberately out of scope.

Implemented in `workflows.py` and structured `list_folders`; covered by `test_workflows.py` and the existing MCP boundary suite.
