# UKR.NET mail plugin ticket map

Source: spec.md

Work the frontier: tickets whose blockers are complete.

| Ticket | Blocked by |
| --- | --- |
| [01 — Connect an account and list folders](issues/01-connect-an-account-and-list-folders.md) | None — can start immediately |
| [02 — Find and inspect messages](issues/02-find-and-inspect-messages.md) | 01 — Connect an account and list folders |
| [03 — Read a selected message](issues/03-read-a-selected-message.md) | 02 — Find and inspect messages |
| [04 — Create and revise drafts](issues/04-create-and-revise-drafts.md) | 01 — Connect an account and list folders |
| [05 — Prepare a threaded reply](issues/05-prepare-a-threaded-reply.md) | 03 — Read a selected message; 04 — Create and revise drafts |
| [06 — Approve and send an exact draft](issues/06-approve-and-send-an-exact-draft.md) | 04 — Create and revise drafts |
| [07 — Inspect a bounded conversation](issues/07-inspect-a-bounded-conversation.md) | 03 — Read a selected message |
| [08 — Retrieve a selected attachment](issues/08-retrieve-a-selected-attachment.md) | 03 — Read a selected message |
| [09 — Install and validate supported clients](issues/09-install-and-validate-supported-clients.md) | 01 — Connect an account and list folders; 06 — Approve and send an exact draft; 13 — Restore IMAP certificate trust |
| [10 — Validate provider behavior and prepare a release](issues/10-validate-provider-behavior-and-prepare-a-release.md) | 05 — Prepare a threaded reply; 06 — Approve and send an exact draft; 07 — Inspect a bounded conversation; 08 — Retrieve a selected attachment; 09 — Install and validate supported clients; 11 — Bound resource use and validate performance |
| [11 — Bound resource use and validate performance](issues/11-bound-resource-use-and-validate-performance.md) | 02 — Find and inspect messages; 03 — Read a selected message; 07 — Inspect a bounded conversation; 08 — Retrieve a selected attachment |
| [12 — Publish to plugin marketplaces](issues/12-publish-to-plugin-marketplaces.md) | 09 — Install and validate supported clients; 10 — Validate provider behavior and prepare a release |
| [13 — Restore IMAP certificate trust](issues/13-restore-imap-certificate-trust.md) | None — can start immediately |
| [14 — Check recent mail efficiently](issues/14-check-recent-mail-efficiently.md) | 02 — Find and inspect messages; 11 — Bound resource use and validate performance |
| [15 — Support Keychain and MCP configuration credentials](issues/15-support-configured-credentials.md) | 01 — Connect an account and list folders |
| [16 — Automate GitHub CI and releases](issues/16-automate-github-ci-and-releases.md) | None — can start immediately; publishing remains subject to ticket 10 and RELEASE.md |
| [17 — Diagnose live IMAP access failure](issues/17-diagnose-live-imap-access.md) | None |
| [18 — Reduce IMAP session churn](issues/18-reduce-imap-session-churn.md) | 17 for live measurements |
| [19 — Reduce repeated message fetches](issues/19-reduce-repeated-message-fetches.md) | None |
| [20 — Streamline draft workflows](issues/20-streamline-draft-workflow.md) | None |
| [21 — Measure MCP call overhead](issues/21-measure-mcp-call-overhead.md) | None |
| [22 — Report recent-mail scope accurately](issues/22-report-recent-mail-scope-accurately.md) | None |
| [23 — Query the inbox directly](issues/23-query-the-inbox-directly.md) | None |
| [24 — Streamline selected message reads](issues/24-streamline-selected-message-reads.md) | None |
| [25 — Search with compound criteria and counts](issues/25-search-with-compound-criteria-and-counts.md) | None |
| [26 — Change read and star state](issues/26-change-read-and-star-state.md) | None |
| [27 — Move and trash selected messages](issues/27-move-and-trash-selected-messages.md) | 25 — Search with compound criteria and counts |
| [28 — Synchronize drafts through IMAP](issues/28-synchronize-drafts-through-imap.md) | 25 — Search with compound criteria and counts |
| [29 — Send bounded outgoing attachments](issues/29-send-bounded-outgoing-attachments.md) | None |
| [30 — Forward a selected message safely](issues/30-forward-a-selected-message-safely.md) | 29 — Send bounded outgoing attachments |
| [31 — Discover likely conversation messages](issues/31-discover-likely-conversation-messages.md) | 25 — Search with compound criteria and counts |
