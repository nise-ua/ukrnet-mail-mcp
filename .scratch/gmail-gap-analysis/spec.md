# Close validated Gmail workflow gaps

Status: ready-for-agent

## Problem Statement

The plugin safely reads, drafts, replies, and optionally sends, but daily workflows still fall back to webmail for durable drafts, triage, filing, attachments, forwarding, richer retrieval, and conversation discovery. Live UKR.NET validation shows these seven areas are implementable over the account's actual IMAP/SMTP connection when scoped to portable semantics.

## User Stories

1. As a UKR.NET user, I want compound searches and accurate folder counts, so that I can find and scope mail without broad repeated scans.
2. As a UKR.NET user, I want to mark selected messages read, unread, starred, or unstarred, so that assistant triage is reflected in my mailbox.
3. As a UKR.NET user, I want to move or trash explicitly selected messages, so that I can finish inbox filing without returning to webmail.
4. As a UKR.NET user, I want drafts synchronized through my mailbox, so that they survive process restarts and remain available in other clients.
5. As a UKR.NET user, I want to attach bounded local files to a reviewed draft, so that ordinary file sends preserve the plugin's approval guarantees.
6. As a UKR.NET user, I want to forward a selected message safely, so that original content and attachments are preserved without copying untrusted content by hand.
7. As a UKR.NET user, I want the plugin to discover a bounded set of likely conversation messages, so that I do not have to assemble candidate UIDs manually.

## Guardrails

- Preserve exact account/mailbox/UID/UIDVALIDITY references, resource bounds, untrusted-content treatment, and exact-payload send approval.
- Mutations target only explicitly selected references, state their effect, require host confirmation, and return per-message outcomes. Never mutate every result of an unreviewed broad search.
- Use typed portable search fields; do not accept Gmail search syntax or claim Gmail labels, categories, thread IDs, archive, or snooze.
- Report provider uncertainty. Draft replacement is not atomic, Trash behavior differs by message type, and conversation grouping is incomplete by nature.
- Never route attachment bytes through model context solely to send or forward them.

## Evidence

- [provider-validation.md](provider-validation.md) records live UKR.NET capabilities and controlled write checks.
- [gmail-research.md](gmail-research.md) records the Gmail baseline with official Google sources.
