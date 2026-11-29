"""Shared limits for network-backed mail operations."""

from functools import wraps
from collections import deque
import math
from threading import BoundedSemaphore
from threading import Lock
import time


MAX_CONCURRENT_MAIL_OPERATIONS = 2
_mail_slots = BoundedSemaphore(MAX_CONCURRENT_MAIL_OPERATIONS)
_search_lock = Lock()
_search_sessions = {}
SEARCH_SESSIONS_PER_MINUTE = 10
_MAX_ACCOUNT_BUCKETS = 256


def acquire_search_session(account):
    """Rate-limit all searches for an account, including new starting UIDs.

    Returns zero on success or seconds until retry. State is process-local.
    """
    now = time.monotonic()
    with _search_lock:
        for key in list(_search_sessions):
            events = _search_sessions[key]
            while events and events[0] <= now - 60:
                events.popleft()
            if not events:
                del _search_sessions[key]
        if account not in _search_sessions and len(_search_sessions) >= _MAX_ACCOUNT_BUCKETS:
            return 60
        events = _search_sessions.setdefault(account, deque())
        if len(events) >= SEARCH_SESSIONS_PER_MINUTE:
            return max(1, math.ceil(events[0] + 60 - now))
        events.append(now)
        return 0


def bounded_mail_operation(function):
    """Reject excess concurrent operations without starting a new connection."""
    @wraps(function)
    def limited(*args, **kwargs):
        if not _mail_slots.acquire(blocking=False):
            return {'error': 'Too many mail operations are running. Wait for them to finish and try again.'}
        try:
            return function(*args, **kwargs)
        finally:
            _mail_slots.release()
    return limited
