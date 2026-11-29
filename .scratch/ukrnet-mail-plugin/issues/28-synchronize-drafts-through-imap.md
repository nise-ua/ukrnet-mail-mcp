# 28 — Synchronize drafts through IMAP

**What to build:** Store supported drafts in UKR.NET's Drafts folder so they survive restarts and appear in other mail clients.

**Priority:** P1

**Blocked by:** 25 — Search with compound criteria and counts

**Status:** resolved

- [x] Create/list/inspect use the validated Drafts role, `\\Draft`, APPEND, UIDPLUS, and stable mailbox/UID/UIDVALIDITY references.
- [x] Update appends a replacement then removes the prior UID with optimistic concurrency; ambiguous or partial outcomes never silently create duplicates or claim atomicity.
- [x] Delete affects only an exact fresh draft reference, and storage is explicitly reported as server-backed rather than silently falling back to process-local.
- [x] Preserve sparse patch semantics, bounds, threading headers, approval guarantees, and cover restart continuity, cross-client visibility, races, Unicode, and cleanup in live tests.

## Comments

Live APPEND to the advertised Drafts folder succeeded. The server's 30 MiB APPEND limit is an upper protocol bound, not a recommended draft limit.

Implemented as explicit `*_server_draft` tools. Replacement reports `atomic: false` and partial/uncertain cleanup instead of silently duplicating.
