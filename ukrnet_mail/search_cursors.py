"""Short-lived single-use continuations for bounded logical searches."""
import secrets
import threading
import time

MAX_SEARCH_SESSIONS = 10
_MAX_CURSORS = 256
_CURSOR_LIFETIME = 300
_lock = threading.Lock()
_cursors = {}


def issue_cursor(account, mailbox, field, query, limit, uidvalidity, start_uid, sessions):
    now = time.monotonic()
    with _lock:
        for key in [key for key, value in _cursors.items() if value['expires'] <= now]:
            del _cursors[key]
        if len(_cursors) >= _MAX_CURSORS:
            return None
        token = secrets.token_urlsafe(24)
        _cursors[token] = {'account': account, 'mailbox': mailbox, 'field': field, 'query': query,
                           'limit': limit, 'uidvalidity': uidvalidity, 'start_uid': start_uid,
                           'sessions': sessions, 'expires': now + _CURSOR_LIFETIME}
        return token


def take_cursor(token, account, mailbox, field, query, limit):
    now = time.monotonic()
    with _lock:
        entry = _cursors.get(token)
        if (entry is None or entry['expires'] <= now or entry['account'] != account
                or entry['mailbox'] != mailbox or entry['field'] != field
                or entry['query'] != query or entry['limit'] != limit):
            return None
        del _cursors[token]
        return entry
