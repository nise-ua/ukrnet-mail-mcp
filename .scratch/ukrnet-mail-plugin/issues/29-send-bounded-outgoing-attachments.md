# 29 — Send bounded outgoing attachments

**What to build:** Attach explicitly selected local files to a draft without sending file bytes through model context.

**Priority:** P1

**Blocked by:** None

**Status:** resolved

- [x] Use opaque local file references resolved by the trusted local server; allow only regular files with bounded count/aggregate size, safe names/media types, and no URL fetching.
- [x] Draft inspection exposes name, media type, size, and digest, not bytes; changed/missing files invalidate approval.
- [x] Approval binds attachment metadata/digest with account, recipients, subject, body, and threading headers; revalidate immediately before the one send attempt.
- [x] Cover MIME construction, Unicode/duplicate names, symlinks, file races, oversize payloads, ambiguous SMTP results, and log/content redaction.

## Comments

The existing live MCP fixture proves a text attachment traverses UKR.NET SMTP. Safe local-file authorization remains the core design work.

Implemented through `attachment_refs`, private trusted-path metadata, SHA-256 approval text, and immediate MIME-time revalidation.
