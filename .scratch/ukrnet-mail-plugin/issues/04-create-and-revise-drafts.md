# 04 — Create and revise drafts

**What to build:** A user creates, lists, inspects, and revises drafts without sending them.

**Blocked by:** 01 — Connect an account and list folders

**Status:** resolved

- [x] Draft storage is secure and its location, synchronization, lifetime, cleanup, and concurrency behavior are defined and disclosed.
- [x] Draft listing is bounded and draft inspection shows recipients, subject, body, and supported attachment details.
- [x] Sparse updates preserve omitted fields and clear fields only when explicitly requested.
- [x] If secure persistence cannot be supported, the limitation is disclosed and sensitive drafts are not silently stored insecurely.

## Comments

Implemented and tested in 4a31415; real-provider behavior remains unverified.
