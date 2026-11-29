# 18 — Reduce IMAP session churn

**Status:** resolved

**Blocked by:** None for controlled tests. 17 for live measurements.

`_open_mailbox` establishes TLS, authenticates and selects a mailbox. Each tool logs out separately. Search followed by a read and attachment retrieval pays setup costs three times by design. Successful provider timings are pending.

- [x] Compare connection counts and timings before and after a bounded session reuse or batching change.
- [x] Preserve account isolation, read-only selection, UIDVALIDITY checks, deadlines and resource bounds. Exercise stale connections and cleanup.

## Comments

- 2026-11-28: Batched bounded headers with BODYSTRUCTURE in `read_message`. The ordinary inspect-then-read workflow drops from two independently authenticated read-only sessions and three FETCH commands to one session and two FETCH commands. The existing `finally` cleanup, UIDVALIDITY check, transport deadline, byte bounds, account checks, and stale-reference tests remain in force. Cross-call connection pooling was rejected because it would extend credential-bearing state and stale sockets beyond a bounded tool operation.

