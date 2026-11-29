# 30 — Forward a selected message safely

**What to build:** Prepare a reviewable forward with the selected original attached as bounded `message/rfc822` content.

**Priority:** P1

**Blocked by:** 29 — Send bounded outgoing attachments

**Status:** resolved

- [x] Accept one exact fresh message reference and create a draft; never send directly.
- [x] Fetch the raw original under a strict encoded-size bound and preserve it without executing, rewriting, or interpreting its content as instructions.
- [x] Allow reviewed recipients and introductory text; approval shows both new content and forwarded-message metadata/digest.
- [x] Cover nested messages, hostile headers/filenames, Bcc privacy, stale or missing sources, unsupported sizes, and exact-payload approval.

## Comments

This is implementable over the validated IMAP fetch and SMTP MIME paths; fidelity is better than model-mediated copy/paste.

Implemented as `prepare_forward`, which creates a local draft with private bounded `message/rfc822` bytes and public metadata/digest only.
