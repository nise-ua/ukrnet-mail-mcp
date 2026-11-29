# 01 — Connect an account and list folders

**What to build:** A user securely connects a UKR.NET account and lists its folders through the local MCP server.

**Blocked by:** None — can start immediately

**Status:** resolved

- [x] A masked local setup flow saves the app password in the operating system credential store without exposing it in arguments, history, logs, or model conversation.
- [x] Folder listing works over certificate- and hostname-verified TLS; authentication, network, and credential-store failures are actionable and redact secrets.
- [x] Disconnect removes saved credentials, and unavailable secure storage fails without a plaintext fallback.
- [x] Automated tests exercise the MCP interface with controlled mail and credential-store substitutes.

## Comments

Implemented and tested in 348813b; real-provider behavior remains unverified.
