# 31 — Discover likely conversation messages

**What to build:** Starting from one selected message, find a bounded same-folder candidate set and apply standards-based conversation grouping.

**Priority:** P2

**Blocked by:** 25 — Search with compound criteria and counts

**Status:** resolved

- [x] Use the seed's Message-ID, References, In-Reply-To, date bounds, and normalized subject to find a bounded candidate set in the selected folder.
- [x] Establish membership only with standard threading evidence; subject, participants, or proximity may find candidates but never prove a relationship alone.
- [x] Return ordered references plus searched scope, limits, missing evidence, and explicit `incomplete`/`uncertain` indicators.
- [x] Cover missing/duplicate IDs, changed subjects, unrelated same-subject mail, long threads, cycles, malformed headers, and resource-limit exits.

## Comments

Cross-folder discovery may be added later as an explicit bounded expansion. Gmail thread-ID fidelity cannot be reproduced over generic IMAP.

Implemented as bounded same-folder `discover_conversation`; subjects are returned for review but never establish membership.
