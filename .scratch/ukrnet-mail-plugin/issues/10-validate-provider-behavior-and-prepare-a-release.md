# 10 — Validate provider behavior and prepare a release

**What to build:** Maintainers validate provider-specific behavior and publish a reproducible, versioned community release.

**Blocked by:** 05 — Prepare a threaded reply; 06 — Approve and send an exact draft; 07 — Inspect a bounded conversation; 08 — Retrieve a selected attachment; 09 — Install and validate supported clients; 11 — Bound resource use and validate performance

**Status:** ready-for-human

- [x] Provide opt-in checks using a dedicated UKR.NET account for authentication, TLS, Unicode, sending, sender restrictions, revocation, and sent-folder behavior without sending to unrelated recipients.
- [x] Verify sent-folder behavior before any append and prevent duplicate sent messages.
- [x] Pin and review dependencies and document reproducible releases, updates, supported runtimes, security contact, responsible disclosure, and uninstall and credential revocation.
- [x] Describe marketplace registration honestly and avoid claiming public directory listing or unverified client support.

## Comments

- 2026-11-28: RELEASE.md records dedicated-account evidence for verified IMAP/SMTP TLS and authentication, a Unicode self-send, alternate-sender rejection, app-password revocation, and read-only Inbox/Sent inspection. The provider created no Sent copy, so the implementation performs no IMAP append. The opt-in checker now supports bounded Message-ID verification and rejects duplicate provider copies. Dependencies are pinned and reviewed; release, update, security, uninstall, revocation, runtime, and marketplace limitations are documented.
- 2026-11-28: Implementation and validation materials are complete, but the approved GitHub release is still waiting for maintainer approval. Keep this story open until the versioned community release is published and verified.
