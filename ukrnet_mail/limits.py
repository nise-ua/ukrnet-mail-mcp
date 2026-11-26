"""Shared limits for network-backed mail operations."""

from functools import wraps
from threading import BoundedSemaphore


MAX_CONCURRENT_MAIL_OPERATIONS = 2
_mail_slots = BoundedSemaphore(MAX_CONCURRENT_MAIL_OPERATIONS)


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
