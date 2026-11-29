# Provider validation and release preparation

**Status: v0.2.0 is published.** The approved GitHub workflow must test and build the exact v0.2.0 tagged commit before publication. Provider access and the claimed macOS Codex marketplace path have been verified. Do not claim Claude, Cursor, another platform, or a public vendor-directory listing. Sending through the MCP server is off by default and available only as an explicit opt-in for clients that collect approval in chat.

## Optional provider checks

Use a dedicated UKR.NET test account and a dedicated application password, never a primary password. Enable external mail access and store the app password through the local masked setup flow described in README. The checker uses that account's local Keychain entry; it does not accept credentials in command arguments or write them to logs. Run from the checkout after installing the package:

Optionally, copy `.env.example` to `.env`, set `UKRNET_TEST_ACCOUNT` to the full lowercase test address, and load it in your terminal with `source .env`. The file is git-ignored; only source files you trust. Leave the application password in Keychain, not in `.env`, environment variables, or chat. Without the variable, the checker prompts for the address. The self-send confirmation remains interactive.

```sh
.venv/bin/python scripts/provider_check.py
```

The default check verifies TLS certificate and hostname checks and authenticates to IMAP and SMTP; it sends nothing. Use the following only when explicitly ready to submit **one** test message to that same account:

```sh
.venv/bin/python scripts/provider_check.py --send-self
```

To make the post-send check reproducible, pass the exact sent-mailbox name shown by folder listing:

```bash
.venv/bin/python scripts/provider_check.py --send-self --verify-sent --sent-mailbox 'Sent'
```

For the opt-in end-to-end MCP suite, load the test account with `source .env` and run:

```sh
UKRNET_LIVE_TEST=1 .venv/bin/python -m unittest discover -s tests -p 'test_live_mcp.py'
```

The first run submits one fixture with a text attachment to the same test account, using the Keychain application password. It stores a fixture identifier in the ignored, owner-only `.env.live-fixture` file and reuses that message on later runs. It never deletes mailbox messages. If the fixture is missing or a send outcome is ambiguous, inspect the mailbox before removing that file to create a new fixture. Normal test discovery skips the live suite unless explicitly enabled.

The script asks you to type the dedicated address again before connecting. It sends only to that address, uses Unicode in subject and body, does not append to Sent, and never retries. SMTP acceptance is not delivery. If the outcome is ambiguous, inspect the account before deciding whether to send again. With `--verify-sent`, it performs read-only Message-ID searches, requires exactly one Inbox copy, reports whether UKR.NET created a Sent copy, and rejects duplicate Sent copies. Manually inspect Unicode rendering. **Never enable an IMAP Sent append until provider behavior has been verified and duplicate prevention designed and tested.** This check does not delete test messages.

These manual checks are still required and are not automated by the checker:

- **Sender restrictions:** consult current provider guidance and, only using the dedicated account and a self-addressed test message, conduct a separately confirmed controlled test of an alternate From/envelope sender. Record whether a rejection occurs and at which protocol step; successful MAIL FROM alone does not establish final acceptance. Never target an unrelated recipient.
- **Revocation:** revoke the dedicated app password in UKR.NET, then repeat the default authentication check and verify that it fails. Create a new dedicated password for any subsequent testing and replace the Keychain entry. A failed test can have other causes, so corroborate that the provider revoked the credential.
- **Sending and client approvals:** the self-send script does not exercise the MCP server's approval flow. Use the experimental chat approval opt-in to test exact-payload approval, expiry, replay, changes, automatic-approval modes and uncertain SMTP outcomes on each client surface before claiming sending support.
- **Client and platform compatibility:** follow the per-surface checklist in [CLIENTS.md](CLIENTS.md). Record versions and evidence; no client is currently verified.

Record the test date, OS, Python and client versions, configuration, results, and any provider behavior without recording passwords, mailbox content, message IDs, or other personal data. Never add provider credentials or raw messages to the repository.

**Evidence, 2026-11-28:** On macOS arm64 with Python 3.13 and a dedicated account, certificate-verified IMAP and SMTP authentication passed. SMTP accepted one Unicode message sent to the same account, and a read-only IMAP inspection found one matching Unicode message in Inbox and none in the detected Sent folder. This limited observation does not prove general Sent behavior or justify appending a copy. The provider rejected a self-addressed submission with an invalid alternate sender with SMTP status 554. After the user revoked the dedicated app password, IMAP authentication was rejected. The opt-in live MCP suite passed using its existing self-addressed fixture. Complete client approval and distribution-channel checks remain outstanding.

Two trial builds with setuptools 80.9.0 and the same `SOURCE_DATE_EPOCH` produced identical wheel hashes but different source-distribution hashes because archive metadata included build-time timestamps. After switching to pinned `uv_build` 0.11.7, two builds from separate clean archives of commit `0044c35` produced identical hashes for both distributions. A clean wheel installation and both entry points passed on macOS arm64 with Python 3.13 and hash-locked dependencies. Rebuild and compare both distributions from the final release commit; subsequent changes invalidate the earlier artifact hashes.

The full GitHub Actions matrix passed for commit `2cbeba4` on 2026-11-28, including Python 3.10–3.14 on Linux, macOS and Windows and the distribution smoke test. The bounded IMAP transport and the live fixture also passed locally on macOS arm64 under Python 3.14 after replacing an unsupported `imaplib` stream interface. Rerun CI against the actual release commit.

## Release readiness

1. Resolve all open release and security tickets, including a safe approval mechanism and the provider and client tests above. Explicitly disclose remaining unsupported features and runtimes.
2. Review all direct and transitive dependencies, their licenses and advisories. `uv.lock` records resolved runtime dependencies and artifact hashes across Python versions and platforms. On 2026-11-28, an export was checked with `pip-audit`: after upgrading MCP to 1.30.0, it reported no known vulnerabilities. [The license inventory](docs/dependency-review.md) records publisher-declared metadata, not a legal assessment or proof for every platform. The build backend is pinned in `pyproject.toml` but its artifact is not recorded in `uv.lock`; complete the build-tool review and validate the lock on every supported runtime and platform before release.
3. From a clean checkout of a specific commit, create a clean build environment using reviewed, locked build tools and dependencies. Run the complete automated suite, build artifacts twice under documented equivalent environments, and compare artifact hashes; investigate differences. Verify a clean installation and an MCP stdio connection from the built artifact on each claimed platform and client. Preserve build commands, Python version, dependency hashes and artifact checksums alongside release notes.
4. Private vulnerability reporting is enabled on the GitHub repository; [SECURITY.md](SECURITY.md) describes the reporting and disclosure process. Confirm the maintainer can receive and monitor reports before release.
5. Create a versioned tag and release only after the maintainer confirms the repository, publisher identity, version, license, release notes, checksums, disclosure contact, and review evidence. Publish only approved artifacts from that exact commit. The repository is public, but the marketplace is not yet published; no public-directory listing is implied.
6. For an update, review the release notes, version, source and hashes, back up any needed local setup, and reinstall the chosen version in a fresh environment; restart the client and re-run its connection check. The project currently has no automatic update channel.

## Uninstall and credential revocation

Use `.venv/bin/ukrnet-mail-setup disconnect` to remove the saved Keychain item. Separately revoke the app password in UKR.NET; deleting the local item does not revoke provider access. Remove the client MCP configuration, the virtual environment, and the checkout when no longer needed. Removing the server or Keychain item cannot recall email content already sent to a model provider or held in client history.

## Continuous integration

Include the fixture-backed Codex evals in regression checks for changes to
mailbox workflows, MCP tool descriptions, or the eval runner. Run the live
suite before release and after changes that affect provider-facing workflows.
These checks use a signed-in Codex CLI and run separately from the unit-test
CI matrix.

```sh
.venv/bin/python scripts/run_codex_evals.py --fixture
source .env
.venv/bin/python scripts/run_codex_evals.py --live
```

The fixture summary case requires a successful message read and checks that
the final response includes the delivery day and time from the seeded message.
Review failures in the local eval report before signing off.

Pull requests and pushes run the offline unittest suite on Linux, macOS and Windows with Python 3.10–3.14. The distribution job builds the source and wheel distributions, checks their metadata, and installs the wheel into a fresh environment to check both command-line entry points. Require every matrix job and the distribution job in branch protection before merging. Tests use substitutes and do not need mailbox credentials; never put provider secrets in pull-request workflows.

To run the checks locally, install the project into a virtual environment and run `python -m unittest discover -s tests`. To exercise packaging, install `build` and `twine` into a separate build environment, run `python -m build` and `python -m twine check dist/*`, then install the wheel into a fresh environment and run both entry points with `--help` from outside the checkout. The CI packaging check is a smoke test, not evidence of a reproducible release or completion of the manual release gates above.

The authoritative package version is `project.version` in `pyproject.toml`. `plugin.json` must use the same version and `.claude-plugin/marketplace.json` must point its `ukrnet-mail` entry at the matching tag. Choose a new version using semantic versioning and review it with the release notes. See [CI and release automation](RELEASE-AUTOMATION.md) for the controlled workflow, required repository settings, approval and recovery. Retain the manual gates above; automation does not establish release readiness.

After building both distributions in a clean directory, validate the stable version, tag, release notes heading, embedded package metadata, plugin version and marketplace ref with Python 3.11 or newer:

```sh
python scripts/check_release.py --tag v0.1.0 --notes release-notes.md --sums SHA256SUMS
```

Replace the example tag with the proposed version. The notes must include a line such as `# v0.1.0`. The command requires exactly the matching wheel and source archive in `dist/`, reads `plugin.json` and `.claude-plugin/marketplace.json` by default, and writes their SHA-256 checksums to `SHA256SUMS`. A passing check does not verify the git tag, release uniqueness, artifact reproducibility or the manual readiness gates, and it does not publish anything. Verify those separately before any release.
