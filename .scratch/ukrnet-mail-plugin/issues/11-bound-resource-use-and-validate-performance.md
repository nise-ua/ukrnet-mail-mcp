# 11 — Bound resource use and validate performance

**What to build:** Keep ordinary mail workflows responsive on the user's computer and avoid excessive requests to the mail provider, including for large or sparse mailboxes.

**Blocked by:** 02 — Find and inspect messages; 03 — Read a selected message; 07 — Inspect a bounded conversation; 08 — Retrieve a selected attachment

**Status:** resolved

- [x] Define and document limits on concurrent operations, network operations per tool invocation, operation duration, and bytes held or returned for search, message reading, conversations, and attachments. Enforce the limits and return an actionable, clearly incomplete result when a limit is reached; release connections and other resources on failure or cancellation.
- [x] No tool invocation automatically traverses an entire mailbox or makes thousands of IMAP requests. A single invocation makes at most 100 IMAP commands after selecting the mailbox, with a lower documented limit wherever practical. Do not silently retry failed operations indefinitely. Explicit user-requested continuation is separate from automatic work and must expose a continuation marker and whether results are incomplete.
- [x] Search pagination handles large and sparse UID ranges without requiring thousands of queries to find a typical result. Use a provider-supported efficient search or pagination strategy rather than walking arbitrarily many fixed-width UID windows. Cap automatic work for a logical search at 100 IMAP commands and 10 authenticated sessions, including retries and continuation; report an explicitly incomplete result when a budget or unsupported provider capability prevents exhaustive results. Further user-requested work must be explicit, rather than an automatic rescan.
- [x] Exercise a controlled mailbox with at least 100,000 messages and sparse UID gaps; verify query and authenticated-session counts and correctness against a reference result, including empty pages, continuation, and limit exhaustion. Show that finding a matching message near the end of the sparse fixture stays within the documented budget or returns an honest incomplete result without implying that no match exists.
- [x] Add automated system-level tests through the public MCP interface with controlled mail substitutes that count connections and IMAP commands, model slow or failing responses and concurrent requests, and exercise large messages and attachments. Verify the documented bounds, cleanup, and actionable partial or timeout results without real credentials.
- [x] Document a reproducible local performance check with fixture sizes, runtime and hardware details, peak process memory and elapsed time, and mail command counts. Record results and explain the limits of substitutes; optional real-provider validation must use a dedicated account and must not cause bulk mail or uncontrolled mailbox scans.

## Comments

Implemented and independently tested in commit 23608af. See PERFORMANCE.md for the measurements and process-local, DNS, and provider-validation limitations.
