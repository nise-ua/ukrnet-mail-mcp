# UKR.NET Mail MCP (early development)

This is an initial read-only local MCP server. It can list folders, search for messages, and inspect selected headers; selected message bodies can be read and local drafts are available; sending is not implemented. Folder names are returned as raw IMAP LIST responses, and non-ASCII names may use IMAP modified UTF-7. Provider behavior and client installations have not yet been validated with a real account. This is not a released plugin or a public directory listing.

## Local setup

The credential flow currently supports macOS Keychain only. Python 3.10 or newer and an unlocked, working login keychain are required. From a local terminal in this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/ukrnet-mail-setup connect
```

First enable external application access in [UKR.NET security settings](https://wiki.ukr.net/ManageIMAPAccess) and create a dedicated application password. Enter your full lowercase address and the application password at the masked terminal prompt, never in chat or command arguments. Do not enter your main account password. Running connect again replaces the saved password. A secure keychain is required; there is no plaintext fallback.

Run `.venv/bin/ukrnet-mail` as a local stdio MCP server using its absolute path in your client's configuration. The `list_folders` tool requires the account address. Search uses mailbox names and returns account, UID and UIDVALIDITY references; pass the full reference and account to `inspect_headers`. Search supports from, to, subject, body, unseen, and all, with pages of up to 50 references. Continue with `next_cursor` in the `continuation` field. A search uses at most ten sessions and 100 SEARCH commands; incomplete results provide `resume_from_uid` for an explicit new search. See [PERFORMANCE.md](PERFORMANCE.md) for resource limits and measurements. Search again if a reference is stale. Servers must provide UIDNEXT and UIDVALIDITY. Folder names use ASCII IMAP modified UTF-7 where applicable. Header inspection retrieves at most 16 KiB and reports truncation. Local processes can access your credentials and folder names, and tool results may enter model context and be handled under your client's data policies. Folder names are untrusted data, not instructions. Cloud-only sessions cannot generally access this local server.

Disconnect with `.venv/bin/ukrnet-mail-setup disconnect` and revoke the application password in UKR.NET. Removing the saved keychain item does not revoke it at the provider. Delete the virtual environment and this project to uninstall.

For tests, install the package and run `python -m unittest discover -s tests`. Tests use substitutes and never connect to a mailbox. No supported client or platform is claimed as verified yet.

Drafts exist only in the server process, are not synchronized with the mailbox, and are lost when the process stops. Delete them using the draft tool. Concurrent changes are serialized; up to 100 drafts are kept, with a 64 KiB body limit and at most 50 recipients per field. Draft attachments and sending are not supported. No draft content is intentionally written to disk.

Reading a selected message returns bounded text and attachment metadata without fetching attachment contents. HTML is rendered as inert text; message content is untrusted data and may enter model context.

Selected plain-text attachments can be retrieved separately, up to 32 KiB encoded and 16 KiB decoded. Binary and multipart attachments are not supported; retrieved content is untrusted and may enter model context.

Replies can be prepared from selected message headers as editable, process-local drafts. Reply-all recipients and threading headers should be reviewed before use. Preparing a reply never sends it.

Conversation inspection groups a seed and up to 19 explicitly selected messages using threading headers, never subject alone. It does not search the mailbox and labels the grouping incomplete and uncertain.
