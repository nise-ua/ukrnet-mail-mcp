"""Send coordinator; not registered until a trusted approval surface is validated."""
import copy
import time

from .limits import bounded_mail_operation

_APPROVAL_SECONDS = 120


def register_send_tool(server, store, confirm, submit):
    """Register with trusted adapters; submit returns True only for full SMTP acceptance."""
    @server.tool()
    @bounded_mail_operation
    def send_draft(account: str, draft_id: str) -> dict:
        """Request local review of an exact draft before submitting it once."""
        result = store.snapshot_for_send(account, draft_id)
        if result is None:
            return {'error': 'Draft not found or already submitted; inspect it before taking further action.'}
        snapshot, revision = result
        if not any(snapshot[field] for field in ('to', 'cc', 'bcc')):
            return {'error': 'Add at least one recipient before requesting approval.'}
        started = time.monotonic()
        try:
            approved = confirm(copy.deepcopy(snapshot)) is True
        except Exception:
            return {'error': 'Trusted confirmation unavailable; message was not sent.'}
        if not approved or time.monotonic() - started >= _APPROVAL_SECONDS:
            return {'error': 'Approval was declined or expired; message was not sent.'}
        if not store.claim_for_send(account, draft_id, revision, started + _APPROVAL_SECONDS):
            return {'error': 'Approval expired, draft changed, or it was already submitted; review its current state.'}
        try:
            accepted = submit(snapshot) is True
        except Exception:
            return {'error': 'Send outcome may be uncertain. Check the mailbox before taking further action; no automatic retry was made.'}
        finally:
            store.finish_send(draft_id)
        if not accepted:
            return {'error': 'Full SMTP acceptance was not confirmed. Check the mailbox before taking further action; no automatic retry was made.'}
        return {'accepted': True, 'message': 'SMTP accepted the message; acceptance is not delivery.'}
