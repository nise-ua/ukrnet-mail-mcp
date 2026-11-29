# UKR.NET feasibility validation

Validated: 2026-11-28 against the configured UKR.NET mailbox.

## Live evidence

The read-only probe established:

- IMAP advertises `IMAP4rev1`, `LIST-STATUS`, `MOVE`, `UIDPLUS`, `LITERAL+`, `IDLE`, and `APPENDLIMIT=31457280`.
- Folder discovery returns explicit `Inbox`, `Sent`, `Drafts`, `Spam`, and `Trash` roles. No native Archive role was advertised.
- `STATUS` returns `MESSAGES`, `UNSEEN`, `UIDNEXT`, and `UIDVALIDITY` for the tested folders.
- The selected Inbox reports permanent `\\Seen`, `\\Flagged`, `\\Answered`, `\\Deleted`, and `$Forwarded` flags.

A controlled synthetic-draft probe established:

- APPEND to the Drafts folder succeeded.
- `\\Seen` and `\\Flagged` changes succeeded and were observable.
- UID MOVE from Drafts to Trash succeeded and removed the source UID.
- The provider did not expose the moved draft as a persistent Trash item in the immediate verification. Folder counts returned to their original values and no uniquely named fixture remained in Drafts or Trash. This behavior must be covered by provider-specific mutation tests rather than assumed to match Gmail.

Existing project evidence in `RELEASE.md` additionally records successful certificate-verified IMAP/SMTP authentication, one accepted self-addressed Unicode message, and a passing live MCP fixture containing a text attachment. This establishes that MIME attachments can traverse UKR.NET SMTP; it does not establish a safe local-file API or a maximum practical SMTP message size.

## Feasibility decisions

| Proposed story | Decision | Evidence and constraint |
| --- | --- | --- |
| Compound search plus folder counts | Feasible | Base IMAP SEARCH and live LIST-STATUS/STATUS support it. Use typed criteria, not Gmail syntax. Attachment presence may require bounded BODYSTRUCTURE post-filtering. |
| Read/unread and star state | Feasible | Permanent `\\Seen`/`\\Flagged` and a successful live STORE round trip. |
| Move and Trash | Feasible with provider tests | MOVE, UIDPLUS, and Trash role are advertised; live MOVE succeeded. Do not promise Gmail-style archive because no Archive role exists. |
| Server-synchronized drafts | Feasible | Drafts role, APPEND limit, UIDPLUS, and successful live APPEND. Updates are append-new/delete-old and need optimistic concurrency; they are not atomic. |
| Outgoing attachments | Feasible | SMTP/MIME path and a live text-attachment fixture already work. Local file authorization, size bounds, and approval binding are implementation work. |
| Forward selected mail | Feasible | A bounded raw RFC 5322 fetch can be attached as `message/rfc822` and sent over the validated SMTP path. It depends on outgoing attachment support. |
| Conversation discovery | Feasible with fidelity limits | Standard Message-ID/References/In-Reply-To search and grouping are available. Bound the search by folder/date/candidate count and always expose incompleteness; Gmail thread parity is impossible over generic IMAP. |

## Not submitted as stories

Gmail labels/categories, native archive semantics, snooze, scheduled send, delegation, confidential mode, Workspace integrations, offline indexing, and Gmail thread IDs are not evidenced by the UKR.NET connection. They should not be promised as portable features. Host-level AI already supplies summarization and drafting, so duplicating Gemini-specific UI is also not a plugin gap.
