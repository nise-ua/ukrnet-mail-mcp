# 12 — Publish to plugin marketplaces

**User story:** As a UKR.NET Mail user, I want to discover and install the integration through supported marketplaces so that I can connect my mailbox without manually configuring an MCP server.

**Blocked by:** 09 — Install and validate supported clients; 10 — Validate provider behavior and prepare a release

**Status:** ready-for-human

## Acceptance criteria

- [x] Identify the target marketplaces and document their current eligibility, packaging, submission, review, and publication requirements, including any restrictions on local MCP servers. Record unsupported or inaccessible marketplaces and the reason.
- [x] Create and validate the required marketplace packages and listing materials for each eligible target, using a versioned release and accurately describing supported platforms, prerequisites, permissions, privacy, limitations, and available mail operations.
- [x] Test installation, account setup, connection, update, and removal from the actual distribution channel on each claimed client and platform. Confirm that credentials remain outside client configuration and model context.
- [ ] Submit eligible packages and address review feedback. Record submission and publication status, listing URLs, and any external approvals or account access needed; do not claim a listing is published until it is live.
- [x] Update the README with verified marketplace installation steps and links for live listings, retaining local setup instructions and clearly identifying any marketplaces still unavailable.

## Comments

The current server is early development, has no published marketplace package, and has not been validated against a real UKR.NET account. Marketplace requirements and eligibility must be checked at implementation time. Sending is currently disabled and must not be advertised as available.

- 2026-11-28: OpenAI's [desktop-only submission guidance](https://developers.openai.com/plugins/deploy/desktop-only) says local MCP submissions require an approved partner and an allowlisted submitting organization. Its [packaging guidance](https://developers.openai.com/plugins/build/plugins) distinguishes local testing marketplaces from the public directory. Eligibility, clean installation, release readiness and publication remain unverified; no submission has been made.
- 2026-11-28: The public Git-backed Codex marketplace is live and installs `v0.1.0`. Verified install, Codex-hosted folder listing with the dedicated account and Keychain, catalog refresh and removal on macOS arm64. Two temporary Git tags verified an update between versions before the public tag was installed. The [release workflow](https://github.com/nise-ua/ukrnet-mail-mcp/actions/runs/46222539107) passed its checks and is waiting for maintainer approval to publish the GitHub release assets. See [marketplace status](../../../docs/marketplace-status.md) for public directory eligibility and deferred channels.
- 2026-11-28: The claimed distribution target is the live public Git-backed Codex marketplace. OpenAI's universal directory is not an eligible target without partner approval and organization allowlisting; Claude and Cursor publication and support were explicitly deferred and are not claimed. GitHub release-asset approval is tracked by the release workflow and does not change the live marketplace installation status.
- 2026-11-28: Keep this story open until a maintainer approves the pending GitHub release, the published assets are verified, and the resulting release URL/status is recorded. This is human-gated external publication work.
