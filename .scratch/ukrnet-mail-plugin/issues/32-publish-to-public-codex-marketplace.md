# 32 — Publish to the public Codex marketplace

**User story:** As a Codex user, I want to find and install UKR.NET Mail directly from OpenAI’s public plugin directory so I can connect my mailbox without adding a Git-backed marketplace manually.

**Blocked by:** Documented UKR.NET authorization, public-directory eligibility, and access to an OpenAI-approved, allowlisted submitting organization, to be confirmed.

**Status:** needs-info

## Acceptance criteria

- [x] Verify OpenAI’s current publication requirements for plugins using a local MCP server. Record the submission route, eligibility, and any partner or organization approvals required.
- [ ] Prepare and validate a versioned plugin package and listing materials that accurately describe setup, permissions, privacy, and supported clients.
- [ ] Submit through an authorized organization and address review feedback until the public listing is live.
- [ ] Verify that an eligible Codex user can discover the listing, install the plugin, and connect a test mailbox. Record the listing URL and tested client/platform, and update the README with verified instructions.

## Comments

Story 12 shipped the public Git-backed marketplace. This follow-up targets OpenAI’s public plugin directory. Story 12 records partner approval and organization allowlisting as prior eligibility requirements. Recheck both before submission.

2026-11-29: Rechecked the official desktop-only submission, general submission and plugin-guideline documentation. Local MCP submissions remain limited to approved partners and require an allowlisted submitting organization plus a verified developer or business identity. The portal route is to create a plugin as “Skills only” and upload a ZIP containing the local server, dependencies and stdio configuration. Publication occurs only after review and an explicit publish action.

The current guidelines add a more fundamental eligibility issue: OpenAI says it cannot approve plugins that primarily act as unofficial connectors to third-party services. This repository describes itself as an independent community integration and contains no evidence of UKR.NET authorization. Before package work or submission, the owner must provide (1) documented UKR.NET authorization for the integration and directory listing and (2) confirmation from an OpenAI representative that the submitting organization is an approved, allowlisted local-MCP partner.

The remaining acceptance criteria are blocked on those two decisions. The package-gap inventory is recorded in `docs/marketplace-status.md`. No ZIP was submitted, no review was initiated, and no public listing or eligible-user installation can truthfully be recorded.
