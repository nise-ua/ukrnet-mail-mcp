# 02 — Find and inspect messages

**What to build:** A user searches a folder and inspects headers before choosing a message to read.

**Blocked by:** 01 — Connect an account and list folders

**Status:** resolved

- [x] Common message attributes can be searched with bounded, paginated results.
- [x] Message references identify the mailbox, UID, and UIDVALIDITY; stale references are rejected.
- [x] Search and inspection avoid changing message flags where possible and handle errors without leaking content.

## Comments

Implemented and tested in c252289; real-provider behavior remains unverified.
