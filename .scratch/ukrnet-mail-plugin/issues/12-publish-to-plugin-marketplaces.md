# 12 — Publish to plugin marketplaces

**User story:** As a UKR.NET Mail user, I want to discover and install the integration through supported marketplaces so that I can connect my mailbox without manually configuring an MCP server.

**Blocked by:** 09 — Install and validate supported clients; 10 — Validate provider behavior and prepare a release

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Identify the target marketplaces and document their current eligibility, packaging, submission, review, and publication requirements, including any restrictions on local MCP servers. Record unsupported or inaccessible marketplaces and the reason.
- [ ] Create and validate the required marketplace packages and listing materials for each eligible target, using a versioned release and accurately describing supported platforms, prerequisites, permissions, privacy, limitations, and available mail operations.
- [ ] Test installation, account setup, connection, update, and removal from the actual distribution channel on each claimed client and platform. Confirm that credentials remain outside client configuration and model context.
- [ ] Submit eligible packages and address review feedback. Record submission and publication status, listing URLs, and any external approvals or account access needed; do not claim a listing is published until it is live.
- [ ] Update the README with verified marketplace installation steps and links for live listings, retaining local setup instructions and clearly identifying any marketplaces still unavailable.

## Comments

The current server is early development, has no published marketplace package, and has not been validated against a real UKR.NET account. Marketplace requirements and eligibility must be checked at implementation time. Sending is currently disabled and must not be advertised as available.

- 2026-11-28: OpenAI's [desktop-only submission guidance](https://developers.openai.com/plugins/deploy/desktop-only) says local MCP submissions require an approved partner and an allowlisted submitting organization. Its [packaging guidance](https://developers.openai.com/plugins/build/plugins) distinguishes local testing marketplaces from the public directory. Eligibility, clean installation, release readiness and publication remain unverified; no submission has been made.
