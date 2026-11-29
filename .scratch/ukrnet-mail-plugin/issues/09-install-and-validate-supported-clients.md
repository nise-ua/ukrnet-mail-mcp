# 09 — Install and validate supported clients

**What to build:** Users install and configure the shared local server in Codex. Claude and Cursor validation is deferred at the user's request.

**Blocked by:** 01 — Connect an account and list folders; 06 — Approve and send an exact draft; 13 — Restore IMAP certificate trust

**Status:** resolved

- [x] Document the Codex community marketplace registration and installation path, and separate local configuration for supported Claude and Cursor surfaces.
- [x] Verify a clean local Codex installation and MCP connection on the target macOS setup. Record approval and automatic-approval behavior for the tested configuration.
- [x] Clearly state prerequisites, local and cloud compatibility limits, model-visible data, and surfaces where sending is disabled.

## Comments

- 2026-11-28: Documented local configuration and current marketplace availability in CLIENTS.md and README.md. No marketplace package exists; the registration and install sequence remains prospective.
- 2026-11-28: The existing registered Codex chat session connected to the server and listed folders. Prior Codex app-server and registered-chat tests exercised acceptance and decline with simulated SMTP, including an automatic-approval configuration. This is not a clean installation or a general client/platform support claim.
- 2026-11-28: Cursor computer access was unavailable. Claude Desktop opened, but automatic approval review rejected a full accessibility-state and screenshot capture because it could expose unrelated private conversations. Claude and Cursor connection, clean installation and approval-mode checks remain pending. No client/platform support claims have been added.
- 2026-11-28: User deferred Claude and Cursor. Built and installed the wheel into a fresh Python 3.13 environment on macOS arm64 and ran both installed entry points from outside the checkout. Codex app-server 0.171.0-alpha.13.2 connected to that installation using a temporary configuration with simulated IMAP and environment credentials. Folder listing succeeded, the fixture password stayed out of the result, and sending was unavailable by default under both `on-request` and `never`. The existing native approval evidence above covers the opt-in prompt with simulated SMTP. Marketplace distribution remains tracked in story 12.
