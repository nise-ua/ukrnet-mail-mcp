# 26 — Change read and star state

**What to build:** Mark a bounded set of selected messages read, unread, starred, or unstarred using standard IMAP flags.

**Priority:** P0

**Blocked by:** None

**Status:** resolved

- [x] Accept only exact references from one account/mailbox, enforce a conservative batch limit, validate UIDVALIDITY, and never accept a search query as the target.
- [x] Express desired final state idempotently and return verified final flags or per-message failures.
- [x] Require ordinary host confirmation and clearly describe the mailbox mutation before execution.
- [x] Cover stale/duplicate UIDs, partial failures, concurrent changes, unsupported flags, read-only selection, and account isolation.

## Comments

Live STORE and FETCH verified persistent `\\Seen` and `\\Flagged` support.

Implemented as the destructive/idempotent `set_message_state` tool with per-UID STORE/FETCH verification.
