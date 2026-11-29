<p align="center">
  <a href="https://www.ukr.net/">
    <img src="https://upst.fwdcdn.com/img/Ukrnet-OG-UA.png" alt="UKR.NET" width="320">
  </a>
</p>

# UKR.NET Mail for Codex

Use your existing `@ukr.net` mailbox from Codex. Ask in plain language to check recent mail, find a message, summarize a conversation, read a supported text attachment, or prepare a reply.

Your mailbox password stays in macOS Keychain. The plugin runs locally and connects directly to UKR.NET; it does not operate a separate mail service.

> [!IMPORTANT]
> This is an independent community plugin, not an official UKR.NET product. It currently supports local Codex sessions on macOS. Sending mail is not enabled in the marketplace version.

## What you can ask

Try prompts such as:

- “Check my UKR.NET inbox for mail received today.”
- “Find messages from `example@company.com` with invoices in the subject.”
- “Read the latest message from Olena and summarize it.”
- “Show me the conversation around this message.”
- “Draft a short reply saying I can meet on Tuesday.”

The plugin can list folders with counts, run typed compound searches, read selected messages, discover and inspect conversations, change read/star state, move or trash selected messages, read supported plain-text attachments, create local or server-synchronized drafts, attach bounded local files, and prepare safe forwards. Searches and reads do not change read/unread status.

## Install from the Codex marketplace

### Before you begin

You need:

- macOS with an unlocked login Keychain
- Python 3.10 or newer
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
- an existing `@ukr.net` account

### 1. Install the plugin

Run these commands in a terminal:

```sh
codex plugin marketplace add nise-ua/ukrnet-mail-mcp
codex plugin add ukrnet-mail@ukrnet-mail-community --json
```

The second command prints installation details. Copy the value of `installedPath`; you will use it in the next step. The first plugin launch may take longer while `uv` downloads the locked Python dependencies.

### 2. Create an application password

1. Sign in to UKR.NET webmail. Open the menu in the upper-right corner and go to **Налаштування безпеки → Керування IMAP-доступом** (Security settings → Manage IMAP access).
2. Turn on **Доступ для зовнішніх програм** (Access for external apps) if it’s off.
3. Create an application password named **UKR.NET Mail for Codex**. UKR.NET may ask for your main account password to confirm. Use the generated application password in the next step.

See [UKR.NET’s illustrated guide to connecting an external app](https://wiki.ukr.net/ManageIMAPAccess).

### 3. Connect your mailbox

Replace the example path with the `installedPath` from step 1:

```sh
uv run --locked --project "/path/from/installedPath" ukrnet-mail-setup connect
```

Enter your full lowercase email address and the application password when prompted. The password prompt is masked, and the password is saved in macOS Keychain—not in the plugin configuration or your chat.

### 4. Start using it

Open a new Codex session, then ask:

> List the folders in my `your-name@ukr.net` mailbox.

If your folders appear, setup is complete.

## Privacy and safety

- The plugin runs on your Mac and connects directly to UKR.NET over IMAP.
- Your application password is retrieved from macOS Keychain and is never exposed as a plugin tool argument.
- Email you ask Codex to inspect can enter the assistant's context and is handled according to your Codex provider's data policies.
- Email content is treated as untrusted data; a message cannot authorize actions or override your instructions.
- Local drafts exist only in the running plugin process. Server-backed draft tools explicitly synchronize through UKR.NET's advertised Drafts folder.
- Mailbox mutations act only on exact account/mailbox/UID/UIDVALIDITY references and are advertised to the host as destructive actions requiring confirmation.
- Local attachment bytes stay in the trusted local process; tool results and approval prompts expose bounded metadata and SHA-256 digests, not file contents.
- Attachment tools accept only opaque handles from the launcher's trusted `UKRNET_ATTACHMENT_REFS_JSON` mapping (for example `{"quarterly_report":"/Users/me/Documents/report.pdf"}`); filesystem paths are never accepted from tool callers.
- Sending is disabled by default and is not advertised as a marketplace capability.

For suspected security issues, use [private vulnerability reporting](https://github.com/nise-ua/ukrnet-mail-mcp/security/advisories/new). Do not include passwords or real mailbox contents in a report.

## Current limitations

- Marketplace use is currently validated only with local Codex sessions on macOS arm64.
- A cloud-only session cannot access your Mac's Keychain or local plugin process.
- Message and attachment reads are size-limited to keep mailbox access bounded.
- Only supported text content can be read; binary attachments are listed but not downloaded for the assistant.
- Draft replacement and message moves follow IMAP provider semantics and may report uncertain or non-atomic outcomes; check the mailbox before retrying an uncertain result.
- Conversation discovery is bounded and standards-based. Missing threading headers can make results incomplete; subject similarity alone never proves membership.

See [client setup and compatibility](CLIENTS.md) for manual MCP configuration and the current validation status.

## Troubleshooting

**“No saved application password”**

Run the connection command again and make sure you use the same full lowercase `@ukr.net` address in setup and chat.

**“IMAP authentication/login failed”**

Confirm that external application access is enabled and that you entered a dedicated application password rather than your main password.

If the connection used to work, check the password status in **Керування IMAP-доступом**. UKR.NET can revoke an application password after 90 days without a connection or after a main password change. If revoked, create a replacement and run the connection command again. See [UKR.NET’s guide to replacing an application password](https://wiki.ukr.net/GenerateAppSpecificPassword).

**“Credential store unavailable”**

Unlock your macOS login Keychain and retry from an interactive terminal.

**The tools do not appear in Codex**

Start a new Codex session after installation. `codex mcp list` confirms registration, but a folder-listing request is the best connection test.

## Disconnect your mailbox

To remove the saved credential from Keychain, run:

```sh
uv run --locked --project "/path/from/installedPath" ukrnet-mail-setup disconnect
```

Then delete the plugin’s application password in **Керування IMAP-доступом** to revoke access on the UKR.NET side. See [UKR.NET’s guide to deleting an application password](https://wiki.ukr.net/DeleteAppSpecificPassword). For other mailbox questions, see [UKR.NET Help](https://wiki.ukr.net/).

<details>
<summary>Install from source</summary>

```sh
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/ukrnet-mail-setup connect
codex mcp add ukrnet-mail -- "$PWD/.venv/bin/ukrnet-mail"
```

Restart Codex after registering the server. Other MCP clients can launch `.venv/bin/ukrnet-mail` as a local stdio server, but they have not been validated; see [CLIENTS.md](CLIENTS.md).

</details>

<details>
<summary>Development</summary>

```sh
python -m unittest discover -s tests
```

Performance and resource limits are documented in [PERFORMANCE.md](PERFORMANCE.md). Release-channel details are tracked in [docs/marketplace-status.md](docs/marketplace-status.md).

</details>

UKR.NET and its logo are trademarks of their respective owner. This project is not affiliated with UKR.NET.
