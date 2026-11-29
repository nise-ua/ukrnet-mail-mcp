# 17 — Diagnose live IMAP access failure

**Status:** resolved

**Blocked by:** None

The connected MCP's default `list_folders` call returned a generic authentication or mailbox-access error in 8.28s on the initial run and about 8.82s on retest. The message does not identify the failing stage. Successful mailbox workflows could not be validated through this connector.

- [x] Distinguish connection, login and mailbox-command failures with safe diagnostic codes and stage timings. Keep credentials and mailbox contents out of diagnostics.
- [x] Restore access on the dedicated test account and rerun the fixture workflows.

## Comments

- 2026-11-28: The separate local fixture suite stopped before starting MCP because macOS Keychain returned error -50. Track this separately from the connected MCP's IMAP response until a shared cause is verified. The existing fixture marker was present.
- 2026-11-28: Added redacted `imap_connect_failed`, `imap_login_failed`, `imap_select_failed`, and `imap_list_failed` codes with the failed stage and per-stage milliseconds. Controlled tests distinguish login, LIST, and connection failures without returning exception text.
- 2026-11-28: The connected dedicated account successfully listed all five folders in 5.4 seconds and returned nine bounded recent Inbox headers with `incomplete: false` in 3.9 seconds. The local live suite still cannot read macOS Keychain from the managed shell (error -50); successful access through the connector proves that is a shell Keychain context issue, not a provider access failure.

