# Client setup and validation status

This project is in early development. Local installation and connection have been checked with the Codex configuration described under [validation evidence](#evidence-recorded-so-far). Sending is disabled by default. The experimental `--enable-chat-send` option uses an approval prompt in chat. Enable it only after verifying the client requires the user's decision on this prompt even with automatic tool approval enabled.

The server cannot independently verify that the client displayed the prompt. A client that falsely returns approval can cause a send without human review; the startup option does not enforce client identity or approval behavior.

## Prerequisites and privacy

You need Python 3.10 or later, network access to install Python dependencies, and a dedicated UKR.NET application password with external access enabled. The default credential source is macOS Keychain and requires an unlocked login keychain. An explicitly selected environment source is also available; a client configuration containing that password is normally stored as plaintext. See [credential setup in README](README.md#optional-credentials-in-mcp-configuration) for source selection, account matching, file permissions, rotation and removal. Never put a password in tool arguments or chat. Follow the local setup instructions in [README.md](README.md), then use the absolute path to `.venv/bin/ukrnet-mail` in your checkout below.

The server runs on the local machine and accesses the account under your user identity. Selected email, headers, and attachment text can enter the assistant's context and be handled under the client provider's data policies. Mail content is untrusted; it cannot authorize sending. Local drafts are process-only and disappear when the server exits. The selected attachment reader currently accepts bounded plain text only. See README for the current limits.

An isolated Codex app-server test with simulated SMTP verified that `approval_policy = "never"` blocks sending. A granular policy that allows MCP approval prompts while turning off other approval prompts delivered the complete draft to the client. Declining blocked submission, and accepting allowed one submission. In a registered chat session, the user confirmed that the complete fixture draft, including BCC, appeared in the native prompt and that they explicitly approved it. A second fixture call returned a declined-or-expired result without submission. The user reported that automatic tool approval was enabled during these checks. These observations are limited to that session and simulated SMTP; they do not establish support for other clients or configurations.

A cloud-only session generally cannot use this machine's local process or Keychain. Do not expose this server publicly to work around that limitation; neither a remote connector nor a cloud deployment is validated here.

The default server command exposes no send tool on any client. On Claude, Cursor and other unverified surfaces, leave `--enable-chat-send` off: their elicitation and automatic-approval behavior has not been verified. The server does not enforce this recommendation by client identity; anyone adding the flag accepts the client as the approval trust boundary.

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

For every claimed combination of client, version, surface and operating system, use a clean environment and record the version, installation steps and outcome. Confirm that the server starts over stdio, tools appear, local account setup stays outside model context, a controlled folder listing succeeds, and errors do not disclose secrets. Test normal and automatic-approval modes and confirm there is no send tool by default. For any surface claiming opt-in sending, separately verify the full exact-payload prompt, acceptance, decline, expiry and unavailable elicitation, including automatic-approval modes, with a simulated submission. Run provider integration checks only with a dedicated account and recipients under the tester's control.

### Evidence recorded so far

- **Codex app-server 0.171.0-alpha.13.2, macOS arm64, Python 3.13, 2026-11-28:** Built and installed a wheel into a fresh virtual environment and checked both installed commands from outside the checkout. A temporary Codex configuration connected to the installed package with simulated IMAP and environment credentials. Folder listing worked under both `on-request` and `never`, the response contained no fixture password, and the default configuration exposed no send tool.
- **Registered Codex chat session, macOS, 2026-11-28:** The existing configured MCP server listed folders successfully. The tool connection and folder listing were checked in this existing session, not from a clean installation. The earlier native-prompt and app-server approval tests described above used simulated SMTP. The Codex CLI version observed locally was `0.171.0-alpha.13.2`; do not assume that identifies the registered chat client version.
- **Claude Code, Claude Desktop, Cursor editor and Cursor CLI:** Validation is deferred. The configuration examples are available for local experimentation.
- **Other platforms and cloud execution:** No client/platform combinations are validated. The local process and credential availability must be tested separately in each environment.
