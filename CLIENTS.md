# Client setup and validation status

This project is in early development. The configuration examples below are **experimental and unverified** on the named clients. No client or platform is claimed as supported until its clean installation, connection and approval behavior are tested. Sending is disabled on every surface: this server currently exposes no send operation. Client-side automatic approvals do not enable sending.

## Prerequisites and privacy

The current credential backend supports macOS Keychain only. You need Python 3.10 or later, a working unlocked login keychain, network access to install Python dependencies, and a UKR.NET application password with external access enabled. Follow the setup instructions in [README.md](README.md), then use the absolute path to `.venv/bin/ukrnet-mail` in your checkout below. Do not put your password in client configuration, arguments or chat.

The server runs on the local machine and accesses the account under your user identity. Selected email, headers, and attachment text can enter the assistant's context and be handled under the client provider's data policies. Mail content is untrusted; it cannot authorize sending. Local drafts are process-only and disappear when the server exits. The selected attachment reader currently accepts bounded plain text only. See README for the current limits.

A cloud-only session generally cannot use this machine's local process or Keychain. Do not expose this server publicly to work around that limitation; neither a remote connector nor a cloud deployment is validated here.

## Codex local MCP

After setup, replace the example path with the actual absolute path and run:

```sh
codex mcp add ukrnet-mail -- "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
codex mcp list
```

Restart or open a new local Codex session and check whether its MCP tools list includes `list_folders`. `codex mcp list` only confirms configuration; a successful tool connection still requires a separate client test. See [Codex MCP documentation](https://developers.openai.com/codex/mcp).

### Community marketplace status

There is currently no published community marketplace or verified plugin package for this project. Do not substitute the repository URL into marketplace installation commands and assume it works. Once a real public Git-backed marketplace, valid plugin manifest and versioned release exist and are validated, users will first register the actual source with `codex plugin marketplace add <marketplace-source>`, then use the plugin browser to install the plugin, and start a new session. Marketplace registration is separate from installation and does not imply a listing in the public directory. See [OpenAI's marketplace packaging guide](https://developers.openai.com/plugins/build/plugins).

## Claude Code local MCP

Use the installed executable's absolute path:

```sh
claude mcp add --transport stdio --scope user ukrnet-mail -- "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
claude mcp list
```

In a new local Claude Code session, use `/mcp` to check connection status. See [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp). This is not a verified client integration.

## Claude Desktop local MCP

On macOS, add the following entry to the existing `mcpServers` object in `~/Library/Application Support/Claude/claude_desktop_config.json` (preserve other entries and use the real absolute executable path):

```json
{
  "mcpServers": {
    "ukrnet-mail": {
      "command": "/absolute/path/to/UkrNetPlugin/.venv/bin/ukrnet-mail"
    }
  }
}
```

Restart Claude Desktop and inspect its local MCP server connection status. Manual local MCP configuration is separate from a remote custom connector; no desktop extension package or directory listing is supplied. See [Claude's local MCP documentation](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop) and [remote connector limitations](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

## Cursor editor and CLI

Add the following to `~/.cursor/mcp.json` for a user-wide configuration, or `.cursor/mcp.json` in a project for project scope. Preserve existing entries and substitute the real absolute executable path:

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

Restart Cursor and check the MCP settings for connection status. Cursor documents that its CLI reads MCP configuration too, but neither the editor nor CLI has been validated with this server. Hosted agents have different configuration and local-access limits. See [Cursor MCP documentation](https://cursor.com/docs/mcp) and [Cursor CLI documentation](https://cursor.com/docs/cli/using).

## Validation before making support claims

For every claimed combination of client, version, surface and operating system, use a clean environment and record the version, installation steps and outcome. Confirm that the server starts over stdio, tools appear, local account setup stays outside model context, a controlled folder listing succeeds, and errors do not disclose secrets. Test normal and automatic-approval modes and confirm there is no send tool. Once a send feature exists, its trusted exact-payload approval and fail-closed behavior need separate end-to-end validation before claiming it works on that surface. Run provider integration checks only with a dedicated account and recipients under the tester's control.
