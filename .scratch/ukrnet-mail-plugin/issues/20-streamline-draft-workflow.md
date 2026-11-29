# 20 — Streamline draft workflows

**Status:** resolved

**Blocked by:** None

`create_draft` returns the complete draft, including its ID. For a newly created draft, listing and inspecting it before an update adds two calls with no new information. Those calls took about 3.5s combined in the initial MCP run. The live test uses both to intentionally verify separate tools.

- [x] Document the shortest create-to-edit workflow using the returned ID.
- [x] Retain list and inspect coverage as explicit test assertions.

## Comments

- 2026-11-28: The tool description and README now direct callers from `create_draft` straight to `update_draft` with the returned ID. The live fixture still asserts list and inspect independently, and the offline draft suite retains their dedicated coverage.

