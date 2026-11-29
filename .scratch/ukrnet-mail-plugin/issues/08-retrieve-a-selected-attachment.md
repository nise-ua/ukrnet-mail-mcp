# 08 — Retrieve a selected attachment

**What to build:** A user explicitly selects an attachment to retrieve, with control over what enters the assistant context.

**Blocked by:** 03 — Read a selected message

**Status:** resolved

- [x] Retrieval uses an unambiguous message and MIME-part reference and enforces safe limits.
- [x] Attachment content is treated as untrusted; unsafe or unsupported retrieval is rejected and its limitation disclosed.

## Comments

Implemented and tested in 69dec65; real-provider behavior remains unverified.
