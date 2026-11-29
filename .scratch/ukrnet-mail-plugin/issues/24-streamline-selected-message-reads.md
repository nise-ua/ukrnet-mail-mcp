# 24 — Streamline selected message reads

**Status:** resolved

**Blocked by:** None

Three independent message reads took 10.7 seconds serially. The inbox summary needed only a few fields, but the caller also passed through full headers and inline-image metadata.

- [x] Compare serial and concurrent reads for a small selection within existing connection and rate limits.
- [x] Project results to the fields needed for the summary, typically sender, subject, date, and relevant body text. Preserve full message details for workflows that need them.

## Comments

- 2026-11-28: Filed from the inbox-check retrospective.
- 2026-11-28: Server workflow instructions now bound selected-read concurrency to two and direct summary callers to project sender, subject, date, and relevant body text while retaining the full `read_message` result for detailed workflows. PERFORMANCE.md compares the observed 10.7-second serial run with the two-wave bounded concurrent workflow; controlled resource tests verify that two calls run together and a third is rejected rather than queued.
