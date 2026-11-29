# 19 — Reduce repeated message fetches

**Status:** resolved

**Blocked by:** None

`inspect_headers`, `prepare_reply` and `inspect_conversation` fetch overlapping header fields in separate calls. `read_message` fetches the body and MIME structure separately from headers. Attachment retrieval fetches MIME structure again to validate the chosen part.

- [x] Measure tool calls and IMAP FETCH counts for read-with-headers, reply preparation and attachment selection. Reduce repeated work where possible while keeping the individual tools available.
- [x] Preserve explicit attachment selection, current reference validation and bounded payloads.

## Comments

- 2026-11-28: `read_message` now returns Date, From, To, Cc, Subject, Message-ID, References, and In-Reply-To from the same first FETCH as BODYSTRUCTURE. Read-with-headers falls from two tools/three FETCH commands to one tool/two FETCH commands. `prepare_reply` intentionally fetches its own authoritative headers before creating a draft, and attachment retrieval intentionally refetches BODYSTRUCTURE before releasing a selected part; accepting model-supplied cached values would weaken reference and part validation. Controlled tests verify the batched request and existing attachment/reply protections.

