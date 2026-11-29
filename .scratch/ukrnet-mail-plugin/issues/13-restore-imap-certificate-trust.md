# 13 — Restore IMAP certificate trust

**Status:** resolved

**Blocked by:** None

The active `ukrnet_mail.list_folders({})` call repeatedly returns `Secure IMAP connection failed. Check network access and system certificates.` The MCP server responds, but mailbox access is unavailable in this session.

- [x] Configure or provision a trusted CA bundle for the Python interpreter that launches the MCP server. Keep certificate and hostname verification enabled.
- [x] Confirm `list_folders({})` returns folders from a freshly launched MCP server using the Codex configuration. Keep account details and folder names out of the issue.

## Comments

- 2026-11-26: The restricted shell failed DNS resolution. With network access, the repo's `.venv` reached `imap.ukr.net:993` but its default Python TLS context loaded zero CA certificates and reported `self-signed certificate in certificate chain`. Using the same `BoundedIMAP4SSL` client with the installed `certifi` bundle verified the hostname over TLS 1.3 and accepted the IMAP greeting and capabilities. OpenSSL also verified the public chain to DigiCert Global Root G2. The probes did not authenticate or access mail. The exact trust settings of the already-running MCP process have not been verified.
- 2026-11-26: Added a `certifi` fallback for Python installations with no default or explicitly configured CA store. All 61 tests passed. After reinstalling into `.venv`, a fresh MCP process launched with the existing Codex configuration listed 10 folders. The session that was already open still returned the old error and needs to reload its MCP server.
