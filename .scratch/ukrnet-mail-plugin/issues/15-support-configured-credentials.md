# 15 — Support Keychain and MCP configuration credentials

**User story:** As a UKR.NET Mail user, I want to choose either macOS Keychain or an application password provided through my MCP client configuration, so that I can connect in environments where Keychain access is unavailable.

**Blocked by:** 01 — Connect an account and list folders

**Status:** resolved

## Acceptance criteria

- [x] Support both the existing macOS Keychain credential and an explicitly configured environment variable passed by the MCP client. Use a dedicated UKR.NET application password, never the primary account password.
- [x] Define and document deterministic credential-source selection, including behavior when both sources are present, when the selected source is missing, and when Keychain fails. Do not silently fall back to plaintext configuration after a Keychain failure.
- [x] Use the selected credential consistently for IMAP and SMTP, associating it with the intended account. Never expose passwords in MCP tool arguments or responses, errors, logs, command-line arguments, or example files.
- [x] Document client configuration for Codex, Claude, and Cursor where supported, including that storing an environment variable in an MCP config file generally saves the password as plaintext. Explain file permissions, credential rotation, removal from both sources, and UKR.NET revocation; do not claim an unverified client integration.
- [x] Preserve the existing Keychain setup and disconnect behavior, clearly identifying that deleting a Keychain item cannot remove a password from a client configuration. Explain how users remove a configured password and restart the server.
- [x] Test both credential sources and their selection, missing credentials, Keychain failures, account matching, and redaction through applicable public interfaces with controlled substitutes. Do not require real credentials in automated tests.

## Comments

- 2026-11-28: User requested an alternative to Keychain using MCP configuration. This is an explicit opt-in alternative, not an automatic insecure fallback.

- 2026-11-28: Implemented by commit fe147bb with subsequent working-tree changes. Six controlled credential tests and three SMTP adapter tests passed on 2026-11-28; client configuration remains unverified per story 09.
