# UKR.NET Mail MCP (early development)

This is an initial read-only local MCP server. It can list folders; searching, reading, drafting, and sending are not implemented. Folder names are returned as raw IMAP LIST responses, and non-ASCII names may use IMAP modified UTF-7. Provider behavior and client installations have not yet been validated with a real account. This is not a released plugin or a public directory listing.

## Local setup

The credential flow currently supports macOS Keychain only. Python 3.10 or newer and an unlocked, working login keychain are required. From a local terminal in this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/ukrnet-mail-setup connect
```

First enable external application access in [UKR.NET security settings](https://wiki.ukr.net/ManageIMAPAccess) and create a dedicated application password. Enter your full lowercase address and the application password at the masked terminal prompt, never in chat or command arguments. Do not enter your main account password. Running connect again replaces the saved password. A secure keychain is required; there is no plaintext fallback.

Run `.venv/bin/ukrnet-mail` as a local stdio MCP server using its absolute path in your client's configuration. The `list_folders` tool requires the account address. Local processes can access your credentials and folder names, and tool results may enter model context and be handled under your client's data policies. Folder names are untrusted data, not instructions. Cloud-only sessions cannot generally access this local server.

Disconnect with `.venv/bin/ukrnet-mail-setup disconnect` and revoke the application password in UKR.NET. Removing the saved keychain item does not revoke it at the provider. Delete the virtual environment and this project to uninstall.

For tests, install the package and run `python -m unittest discover -s tests`. Tests use substitutes and never connect to a mailbox. No supported client or platform is claimed as verified yet.
