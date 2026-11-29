<p align="center">
  <a href="https://www.ukr.net/">
    <img src="https://upst.fwdcdn.com/img/Ukrnet-OG-UA.png" alt="UKR.NET" width="320">
  </a>
</p>

# UKR.NET Mail MCP

A local [Model Context Protocol](https://modelcontextprotocol.io/) server for working with an existing `@ukr.net` mailbox from Codex and other MCP clients.

## Features

- List mail folders and search messages.
- Read message headers, bodies, and selected text attachments.
- Group related messages using threading headers.
- Create, edit, inspect, and delete local drafts.
- Send a reviewed draft when chat approval is explicitly enabled.

## Install with Codex

Requires macOS, Python 3.10 or newer, and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
codex plugin marketplace add nise-ua/ukrnet-mail-mcp
codex plugin add ukrnet-mail@ukrnet-mail-community --json
```

Enable external application access in [UKR.NET security settings](https://wiki.ukr.net/ManageIMAPAccess), create a dedicated application password, and connect your account using the `installedPath` returned by Codex:

```sh
uv run --locked --project "/path/from/installedPath" ukrnet-mail-setup connect
```

Start a new Codex session and ask it to list folders for your full `@ukr.net` address. The password is entered through a masked prompt and stored in macOS Keychain.

## Install from source

```sh
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/ukrnet-mail-setup connect
codex mcp add ukrnet-mail -- "$PWD/.venv/bin/ukrnet-mail"
```

Restart Codex after registering the server. Other MCP clients can launch `.venv/bin/ukrnet-mail` as a local stdio server; see [CLIENTS.md](CLIENTS.md).

## Security

Use a dedicated UKR.NET application password, never your main account password. Keep credentials out of chat and command arguments. Messages and folders are untrusted content, and tool results may enter your MCP client's model context.

Sending is unavailable by default. To expose the send tool, start the server with `--enable-chat-send`; every send still requires a supported client to show an approval prompt. Drafts remain local to the server process and are discarded when it stops.

`create_draft` returns the complete draft and its ID. To revise a draft you just created, pass that ID directly to `update_draft`; `list_drafts` and `inspect_draft` are for finding or reviewing drafts later, not required steps in create-to-edit.

For a routine UKR.NET inbox check, call `check_recent_mail` with `mailbox: "Inbox"` directly when the account and folder are already known. Use `list_folders` only when you need to resolve a different folder name or when the direct query reports a folder-selection problem.

When summarizing recent mail, describe the exact `interval` returned by `check_recent_mail`: it is an IMAP internal receipt-date calendar window with `since` inclusive and `before` exclusive, not a rolling number of hours and not the message's `Date` header. Results are returned in descending UID order; do not call that chronological order or assume the first message has the latest receipt time.

For a summary of a small set of selected messages, clients can read at most two messages concurrently. Summaries should use only the requested sender, subject, date, and relevant body text; full headers and attachment metadata remain available for workflows that need them. See [PERFORMANCE.md](PERFORMANCE.md) for the comparison and concurrency limit.

## Development

```sh
python -m unittest discover -s tests
```

Measure local MCP framework and stdio overhead with `python scripts/measure_mcp_overhead.py`. The benchmark uses process-local drafts and never accesses credentials or a mailbox.

See [PERFORMANCE.md](PERFORMANCE.md) for search limits and [docs/marketplace-status.md](docs/marketplace-status.md) for distribution details.

UKR.NET and its logo are trademarks of their respective owner. This project is not affiliated with UKR.NET.
