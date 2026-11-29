# 27 — Move and trash selected messages

**What to build:** Move explicitly selected messages to a discovered folder, with a Trash convenience action using the validated provider role.

**Priority:** P0

**Blocked by:** 25 — Search with compound criteria and counts

**Status:** resolved

- [x] Generic move targets a structured folder identifier; Trash resolves only the advertised `\\Trash` role and never guesses a name.
- [x] Use UID MOVE and UIDPLUS mappings where returned, validate source UIDVALIDITY, and surface destination uncertainty or provider-specific disappearance honestly.
- [x] Enforce small batches, exact references, explicit confirmation, idempotency guidance, and per-message outcomes without expunging unrelated mail.
- [x] Test Inbox-to-folder, folder-to-Trash, draft-to-Trash, stale references, partial failures, and delayed destination visibility against controlled and live fixtures.

## Comments

Live UID MOVE succeeded. UKR.NET exposed no Archive role, so Gmail-style archive is excluded; users may explicitly choose a destination folder instead.

Implemented as the destructive `move_messages` tool; it consumes discovered identifiers/roles and never guesses Trash or Archive names.
