# 03 — Read a selected message

**What to build:** A user reads a chosen message and sees attachment metadata while controlling the content shared with the assistant.

**Blocked by:** 02 — Find and inspect messages

**Status:** resolved

- [x] Selected messages support Unicode and return bounded content; oversized content is clearly identified.
- [x] HTML is rendered as inert text without executing active content or loading remote resources.
- [x] Attachment metadata is available without retrieving attachment contents, and message content is identified as untrusted data.

## Comments

Implemented and tested in e638a2f and 4c414bc; real-provider behavior remains unverified.
