# UKR.NET Mail MCP (early development)

This early-development local MCP server can list folders, search and read selected messages, and create local drafts. Sending is disabled by default. Folder names are returned as raw IMAP LIST responses, and non-ASCII names may use IMAP modified UTF-7. Some provider behavior has been verified with a dedicated account; the Codex community marketplace has been tested on macOS arm64.

## Install via marketplace

The [UKR.NET Mail community marketplace](https://github.com/nise-ua/ukrnet-mail-mcp/blob/main/.claude-plugin/marketplace.json) offers version [0.1.0](https://github.com/nise-ua/ukrnet-mail-mcp/tree/v0.1.0) for local Codex on macOS arm64. Install Python 3.10 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/), and make `uv` available on Codex's PATH. The first launch downloads dependencies.

```sh
codex plugin marketplace add nise-ua/ukrnet-mail-mcp
codex plugin add ukrnet-mail@ukrnet-mail-community --json
```

Enable external app access in UKR.NET and create an application password. Substitute the install result's `installedPath` in the following command. The masked prompt saves the password in macOS Keychain. If you already configured that account in Keychain, it can be reused.

```sh
uv run --locked --project "/path/from/installedPath" ukrnet-mail-setup connect
```

Start a fresh local Codex session and ask the plugin to list folders for your full `@ukr.net` address. Keep the application password out of the conversation and client configuration. Folder listing was verified on Codex CLI and app-server 0.171.0-alpha.13.2 with Python 3.13 and macOS arm64. If first launch fails with an incomplete Python environment, remove the plugin and reinstall it before starting a fresh session.

To update, run `codex plugin marketplace upgrade ukrnet-mail-community`, then repeat the install command. To uninstall, run `codex plugin remove ukrnet-mail@ukrnet-mail-community`. You can also remove the catalog with `codex plugin marketplace remove ukrnet-mail-community`. To remove the saved password, run the setup command with `disconnect` before uninstalling, and revoke it in UKR.NET.

The OpenAI public directory, Claude marketplaces and Cursor Marketplace are currently unavailable for this package. See [marketplace status](docs/marketplace-status.md) and [manual local setup](#local-setup).

## What this is for

UKR.NET Mail MCP connects an MCP-compatible assistant or client to an existing `@ukr.net` mailbox. MCP (Model Context Protocol) lets a client discover and call tools provided by a server. Here, the server runs on your computer, communicates with the client over standard input and output, and uses a secure IMAP connection to access your mail. It is intended to help you find and understand messages and prepare responses from your assistant's interface.

For example, you can ask a compatible client to find messages from a sender, read a selected message, or prepare a reply for you to review. The available tools can:

- List folders, search by sender, recipient, subject or body, and find unread or all messages.
- Inspect message headers and read selected messages without marking them as read. Reading a message includes attachment metadata; a separate tool can retrieve an explicitly selected plain-text attachment up to 16 KiB.
- Group up to 20 explicitly selected messages using their threading headers; the result may be incomplete or uncertain.
- Create, inspect, edit and delete temporary local drafts, including reply drafts. Drafts are stored locally.

The server does not provide the UKR.NET website, a mailbox, or an email client of its own. You need an existing account and an MCP client that can run local servers. See [CLIENTS.md](CLIENTS.md) for client-related information.

## About UKR.NET

[UKR.NET Mail](https://accounts.ukr.net/login?lang=en) is a Ukrainian email service offering `@ukr.net` addresses, webmail and mobile apps. UKR.NET also operates a [news portal](https://www.ukr.net/). This project concerns the mail service: it accesses an existing mailbox through IMAP, the standard protocol used by external email applications to read mail. UKR.NET requires users to enable external application access and generate an application password; its [setup instructions](https://wiki.ukr.net/ManageIMAPAccess) describe that process.

## Local setup

Python 3.10 or newer is required. The default credential source is macOS Keychain, which requires an unlocked, working login keychain. From a local terminal in this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install .
```

For Keychain mode, run `.venv/bin/ukrnet-mail-setup connect` after installation. Skip this command if you choose the environment configuration below.

First enable external application access in [UKR.NET security settings](https://wiki.ukr.net/ManageIMAPAccess) and create a dedicated application password. Enter your full lowercase address and the application password at the masked terminal prompt, never in chat or command arguments. Do not enter your main account password. Running connect again replaces the saved password. Keychain errors never trigger a fallback to environment credentials.

## Connect an MCP client

Complete local setup first, then choose a client below. These examples configure a **local MCP server**, not a packaged plugin or marketplace installation. They are experimental and have not yet been verified with these clients or a real UKR.NET account. The server must be accessible to the client process; a cloud-only session generally cannot use it. Keychain mode also requires an unlocked macOS Keychain.

Replace `/absolute/path/to/UkrNetPlugin` in each example with the actual checkout path. To find the executable path, run `pwd` in the project directory and append `/.venv/bin/ukrnet-mail`. Keep the project and virtual environment in place. Keychain is the default; the explicitly selected configuration alternative below stores a password in the client environment.

### Codex

In a terminal, register the server and check its configuration:

```sh
codex mcp add ukrnet-mail -- "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
codex mcp list
```

Start a new local session and check its available MCP tools. See the [Codex MCP documentation](https://developers.openai.com/codex/mcp).

For Keychain mode, to save a default address for folder listing and search across sessions, add this line to the existing `[mcp_servers.ukrnet-mail]` entry in your local Codex config and restart the session. In environment mode, `UKRNET_ACCOUNT` already supplies the default, so this line is unnecessary:

```toml
args = ["--account", "you@ukr.net"]
```

Use your full lowercase address. In the default mode, the application password stays in macOS Keychain. An explicit `account` on a tool call takes precedence, and message tools still use the full reference returned by search.

### Claude Code

Register the server for your user account, then list configured servers:

```sh
claude mcp add --transport stdio --scope user ukrnet-mail -- "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
claude mcp list
```

Start a new local session and use `/mcp` to check its status. See the [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp).

### Claude Desktop

On macOS, add the server to `~/Library/Application Support/Claude/claude_desktop_config.json`. If the file already contains servers, add `ukrnet-mail` inside its existing `mcpServers` object and preserve the other entries:

```json
{
  "mcpServers": {
    "ukrnet-mail": {
      "command": "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
    }
  }
}
```

Restart Claude Desktop and check the server connection. See [Claude's local MCP documentation](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop).

### Cursor

Add this entry to `~/.cursor/mcp.json` for your user account, or to `.cursor/mcp.json` in a project. Preserve any existing entries:

```json
{
  "mcpServers": {
    "ukrnet-mail": {
      "type": "stdio",
      "command": "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
    }
  }
}
```

Restart Cursor and check MCP settings for the connection. See the [Cursor MCP documentation](https://cursor.com/docs/mcp).

### VS Code with GitHub Copilot

Create or edit `.vscode/mcp.json` in a trusted workspace, preserving existing entries:

```json
{
  "servers": {
    "ukrnet-mail": {
      "type": "stdio",
      "command": "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
    }
  }
}
```

Start the server from the MCP controls, enable its tools in Copilot Chat, and check that it connects. See the [VS Code MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).

### Optional: credentials in MCP configuration

Use this alternative only if you deliberately choose to store the dedicated UKR.NET application password in the client configuration. Client configuration files usually store environment values as **plaintext**. Restrict access to your user (for example, `chmod 600` on the configuration file), secure backups, and avoid committing or sharing the file. Processes with access to the environment can also read the password. Never use your primary account password or enter a password in a command line or chat.

Set all three environment variables for the server: `UKRNET_CREDENTIAL_SOURCE` to `environment`, `UKRNET_ACCOUNT` to the full lowercase account address, and `UKRNET_APP_PASSWORD` to the dedicated application password. Enter the password directly in your client's private configuration, replacing the placeholder below; do not save a real password in an example file. For Codex, add this table under the existing server configuration:

```toml
[mcp_servers.ukrnet-mail.env]
UKRNET_CREDENTIAL_SOURCE = "environment"
UKRNET_ACCOUNT = "you@ukr.net"
UKRNET_APP_PASSWORD = "<enter-application-password-in-private-config>"
```

For Claude Code, Claude Desktop, or Cursor, add this `env` object to the existing `ukrnet-mail` server entry in the corresponding client configuration:

```json
"env": {
  "UKRNET_CREDENTIAL_SOURCE": "environment",
  "UKRNET_ACCOUNT": "you@ukr.net",
  "UKRNET_APP_PASSWORD": "<enter-application-password-in-private-config>"
}
```

Restart the client and server after changing configuration. These configuration examples have not been validated with each client. In environment mode, `UKRNET_ACCOUNT` is also the default account for folder listing and search; no `--account` argument is needed. An explicit `--account` takes precedence, but environment credentials only work for the exact configured account, including when an explicit tool account is supplied. Missing values, an account mismatch, or an unknown source fail closed. If `UKRNET_CREDENTIAL_SOURCE` is absent or `keychain`, only Keychain is used even if the other environment variables are present; missing Keychain credentials and Keychain failures do not fall back.

To rotate a password, create a replacement application password at UKR.NET, update whichever source you selected, restart the server, and revoke the old password at UKR.NET. For Keychain, rerun the masked `connect` setup. To remove access, delete `UKRNET_APP_PASSWORD` and the other UKR.NET environment entries from every client configuration and restart the server, and run `ukrnet-mail-setup disconnect` for the account to remove its Keychain item. Deleting the Keychain item cannot remove a password stored in a client configuration; deleting either local copy does not revoke it at UKR.NET. Revoke the application password in UKR.NET security settings as well.

### Experimental sending with approval in chat

For development and testing, add `--enable-chat-send` to the MCP server's startup arguments and restart the session. The default launch has no send tool. Enable this only in a client you have verified shows the full approval prompt to the user and waits for their decision, including when automatic tool approval is enabled. MCP calls this interactive prompt *elicitation*. See [CLIENTS.md](CLIENTS.md) for the limited validation performed; client configurations are not generally supported yet.

The server trusts the client's elicitation response. It cannot independently detect a client that reports approval without showing the prompt, so enabling sending with such a client can allow messages to be sent without human review.

Ask the client to send a specific draft. Review the sender, all recipients including BCC, subject, and body in the chat approval prompt, then approve and submit the prompt within two minutes. An ordinary chat reply can request sending, but the client must return your decision from the approval prompt. A declined, expired, or unavailable prompt or a changed draft prevents submission. Sending attachments is unavailable. SMTP acceptance does not confirm delivery. If the outcome is uncertain, check the mailbox before sending again.

### Check the connection

In a new local session, check that the client lists the server and its `list_folders` tool, then ask it to list folders for your full lowercase `@ukr.net` address. Configuration appearing in a list alone does not confirm that the server started or authenticated. If it fails, check the executable path, the client's server logs, your unlocked Keychain, and UKR.NET external access and application password settings. See [CLIENTS.md](CLIENTS.md) for additional client notes and validation status.

Run `.venv/bin/ukrnet-mail` as a local stdio MCP server using its absolute path in your client's configuration. Search returns account, mailbox, UID and UIDVALIDITY references; use the full reference to inspect headers or read a message. Search supports from, to, subject, body, unseen, and all, with pages of up to 50 references. Continue a search by passing `next_cursor` as `continuation`. ESEARCH-capable servers can find sparse matches efficiently; otherwise each request searches at most ten 500-UID windows and reports incomplete results and a resume point when it stops early. A logical search is limited to ten sessions and 100 SEARCH commands; see [PERFORMANCE.md](PERFORMANCE.md) for details and limitations. Search again if a reference is stale. Servers must provide UIDNEXT and UIDVALIDITY. Folder names use ASCII IMAP modified UTF-7 where applicable. Header and message content is bounded, and HTML is returned as inert text. Message and folder data are untrusted, not instructions. Local processes can access your credentials and mail, and tool results may enter model context and be handled under your client's data policies. Cloud-only sessions cannot generally access this local server.

Drafts exist only in the server process, are not synchronized with the mailbox, and are lost when the process stops. Delete a draft with the local draft tool. Concurrent draft changes are serialized; up to 100 drafts are kept, with a 64 KiB body limit and at most 50 recipients per field. Draft attachments are unsupported. No draft content is intentionally written to disk.

Disconnect from Keychain with `.venv/bin/ukrnet-mail-setup disconnect`; also remove any configured environment credentials and restart the server, then revoke the application password in UKR.NET. Removing the saved Keychain item does not remove client configuration or revoke the password at the provider. Delete the virtual environment and this project to uninstall.

For tests, install the package and run `python -m unittest discover -s tests`. Tests use substitutes and never connect to a mailbox. No supported client or platform is claimed as verified yet.
