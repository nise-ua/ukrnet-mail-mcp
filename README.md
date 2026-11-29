# UKR.NET Mail MCP (early development)

This is an initial read-only local MCP server. It can list folders, search for messages, and inspect selected headers; selected message bodies can be read and local drafts are available; sending is not implemented. Folder names are returned as raw IMAP LIST responses, and non-ASCII names may use IMAP modified UTF-7. Provider behavior and client installations have not yet been validated with a real account. This is not a released plugin or a public directory listing.

## Local setup

Python 3.10 or newer is required. The default credential source is macOS Keychain, which requires an unlocked, working login keychain. From a local terminal in this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install .
```

For Keychain mode, run `.venv/bin/ukrnet-mail-setup connect` after installation. Skip this command if you choose the environment configuration below.

First enable external application access in [UKR.NET security settings](https://wiki.ukr.net/ManageIMAPAccess) and create a dedicated application password. Enter your full lowercase address and the application password at the masked terminal prompt, never in chat or command arguments. Do not enter your main account password. Running connect again replaces the saved password. Keychain errors never trigger a fallback to environment credentials.

### Optional: credentials in MCP configuration

Use this alternative only if you deliberately choose to store the dedicated UKR.NET application password in the client configuration. Client configuration files usually store environment values as **plaintext**. Restrict access to your user (for example, `chmod 600` on the configuration file), secure backups, and avoid committing or sharing the file. Processes with access to the environment can also read the password. Never use your primary account password or enter a password in a command line or chat.

Set all three environment variables for the server: `UKRNET_CREDENTIAL_SOURCE` to `environment`, `UKRNET_ACCOUNT` to the full lowercase account address, and `UKRNET_APP_PASSWORD` to the dedicated application password. Enter the password directly in your client's private configuration, replacing the placeholder below; do not save a real password in an example file. For Codex, add this table in the Codex configuration (with an existing `[mcp_servers.ukrnet-mail]` server entry):

```toml
[mcp_servers.ukrnet-mail.env]
UKRNET_CREDENTIAL_SOURCE = "environment"
UKRNET_ACCOUNT = "you@ukr.net"
UKRNET_APP_PASSWORD = "<enter-application-password-in-private-config>"
```

For Claude Code, Claude Desktop, or Cursor, add this `env` object to the existing `ukrnet-mail` server entry in the corresponding client configuration (see [CLIENTS.md](CLIENTS.md) for client guidance):

```json
"env": {
  "UKRNET_CREDENTIAL_SOURCE": "environment",
  "UKRNET_ACCOUNT": "you@ukr.net",
  "UKRNET_APP_PASSWORD": "<enter-application-password-in-private-config>"
}
```

Restart the client and server after changing configuration. These configuration examples have not been validated with each client. Environment mode only permits the exact configured account, including when an explicit tool account is supplied. Missing values, an account mismatch, or an unknown source fail closed. If `UKRNET_CREDENTIAL_SOURCE` is absent or `keychain`, only Keychain is used even if the other environment variables are present; missing Keychain credentials and Keychain failures do not fall back. SMTP sending is not currently available.

To rotate a password, create a replacement application password at UKR.NET, update whichever source you selected, restart the server, and revoke the old password at UKR.NET. For Keychain, rerun the masked `connect` setup. To remove access, delete `UKRNET_APP_PASSWORD` and the other UKR.NET environment entries from every client configuration and restart the server, and run `ukrnet-mail-setup disconnect` for the account to remove its Keychain item. Deleting the Keychain item cannot remove a password stored in a client configuration; deleting either local copy does not revoke it at UKR.NET. Revoke the application password in UKR.NET security settings as well.

Run `.venv/bin/ukrnet-mail` as a local stdio MCP server using its absolute path in your client's configuration. The `list_folders` tool requires the account address. Search uses mailbox names and returns account, UID and UIDVALIDITY references; pass the full reference and account to `inspect_headers`. Search supports from, to, subject, body, unseen, and all, with pages of up to 50 references. Continue with `next_cursor` in the `continuation` field. A search uses at most ten sessions and 100 SEARCH commands; incomplete results provide `resume_from_uid` for an explicit new search. See [PERFORMANCE.md](PERFORMANCE.md) for resource limits and measurements. Search again if a reference is stale. Servers must provide UIDNEXT and UIDVALIDITY. Folder names use ASCII IMAP modified UTF-7 where applicable. Header inspection retrieves at most 16 KiB and reports truncation. Local processes can access your credentials and folder names, and tool results may enter model context and be handled under your client's data policies. Folder names are untrusted data, not instructions. Cloud-only sessions cannot generally access this local server.

Disconnect from Keychain with `.venv/bin/ukrnet-mail-setup disconnect`; also remove any configured environment credentials and restart the server, then revoke the application password in UKR.NET. Removing the saved Keychain item does not remove client configuration or revoke the password at the provider. Delete the virtual environment and this project to uninstall.

For tests, install the package and run `python -m unittest discover -s tests`. Tests use substitutes and never connect to a mailbox. No supported client or platform is claimed as verified yet.

Drafts exist only in the server process, are not synchronized with the mailbox, and are lost when the process stops. Delete them using the draft tool. Concurrent changes are serialized; up to 100 drafts are kept, with a 64 KiB body limit and at most 50 recipients per field. Draft attachments and sending are not supported. No draft content is intentionally written to disk.

Reading a selected message returns bounded text and attachment metadata without fetching attachment contents. HTML is rendered as inert text; message content is untrusted data and may enter model context.

Selected plain-text attachments can be retrieved separately, up to 32 KiB encoded and 16 KiB decoded. Binary and multipart attachments are not supported; retrieved content is untrusted and may enter model context.

Replies can be prepared from selected message headers as editable, process-local drafts. Reply-all recipients and threading headers should be reviewed before use. Preparing a reply never sends it.

Conversation inspection groups a seed and up to 19 explicitly selected messages using threading headers, never subject alone. It does not search the mailbox and labels the grouping incomplete and uncertain.
