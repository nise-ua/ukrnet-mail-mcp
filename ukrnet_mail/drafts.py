"""Process-local, bounded drafts; no draft data is written to disk."""
import secrets
import threading
import time
from .workflows import attachment_metadata

from mcp.server.fastmcp import FastMCP

_MAX_DRAFTS = 100
_MAX_BODY_BYTES = 64 * 1024
_MAX_RECIPIENTS = 50
_MAX_HEADER_BYTES = 998
_FIELDS = {'to', 'cc', 'bcc', 'subject', 'body', 'attachment_refs'}


class DraftStore:
    def __init__(self):
        self._lock = threading.RLock()
        self._drafts = {}
        self._revisions = {}
        self._send_claims = {}
        self._sending = set()

    @staticmethod
    def _account(account):
        return bool(account and account == account.lower() and account.endswith('@ukr.net') and account.split('@')[0])

    @staticmethod
    def _normalize(fields):
        if not isinstance(fields, dict) or set(fields) - _FIELDS:
            raise ValueError('Only recipients, subject, body and attachment_refs are supported.')
        result = {}
        for key, value in fields.items():
            if key == 'attachment_refs':
                result['attachments'] = attachment_metadata(value or [])
            elif key in ('to', 'cc', 'bcc'):
                if value is None:
                    value = []
                if not isinstance(value, list) or len(value) > _MAX_RECIPIENTS or any(not isinstance(v, str) or not v or len(v.encode('utf-8')) > _MAX_HEADER_BYTES or '\r' in v or '\n' in v for v in value):
                    raise ValueError('Recipients must be lists of at most 50 nonempty single-line strings.')
                result[key] = list(value)
            else:
                if value is None:
                    value = ''
                if not isinstance(value, str) or len(value.encode('utf-8')) > (_MAX_BODY_BYTES if key == 'body' else _MAX_HEADER_BYTES) or (key == 'subject' and ('\r' in value or '\n' in value)):
                    raise ValueError('Subject or body exceeds its limit or has an invalid value.')
                result[key] = value
        return result

    @staticmethod
    def _copy(draft, private=False):
        result = {key: list(value) if isinstance(value, list) else value for key, value in draft.items()}
        if not private:
            result['attachments'] = [{k: v for k, v in item.items()
                                      if k in ('name', 'media_type', 'size', 'sha256', 'privacy_warning') and v is not None}
                                     for item in draft.get('attachments', [])]
        return result

    def create(self, account, fields, threading_headers=None):
        if not self._account(account):
            return {'error': 'Provide your full lowercase @ukr.net account address.'}
        try:
            changes = self._normalize(fields)
        except (ValueError, UnicodeError) as exc:
            return {'error': str(exc)}
        with self._lock:
            if len(self._drafts) >= _MAX_DRAFTS:
                return {'error': 'Draft capacity reached; delete a draft first.'}
            draft_id = secrets.token_urlsafe(18)
            draft = {'id': draft_id, 'account': account, 'to': [], 'cc': [], 'bcc': [], 'subject': '', 'body': '', 'attachments': [], 'in_reply_to': '', 'references': ''}
            draft.update(changes)
            if threading_headers:
                draft.update(threading_headers)
            self._drafts[draft_id] = draft
            self._revisions[draft_id] = 0
            return self._copy(draft)

    def list(self, account, offset, limit):
        if not self._account(account) or not 0 <= offset <= _MAX_DRAFTS or not 1 <= limit <= 50:
            return {'error': 'Invalid account, offset or limit (1–50).'}
        with self._lock:
            drafts = [d for d in self._drafts.values() if d['account'] == account]
            page = drafts[offset:offset + limit]
            return {'drafts': [{'id': d['id'], 'subject': d['subject']} for d in page], 'next_offset': offset + limit if offset + limit < len(drafts) else None}

    def get(self, account, draft_id):
        with self._lock:
            draft = self._drafts.get(draft_id)
            return self._copy(draft) if draft and draft['account'] == account else {'error': 'Draft not found.'}

    def update(self, account, draft_id, fields):
        try:
            changes = self._normalize(fields)
        except (ValueError, UnicodeError) as exc:
            return {'error': str(exc)}
        with self._lock:
            draft = self._drafts.get(draft_id)
            if not draft or draft['account'] != account:
                return {'error': 'Draft not found.'}
            if draft_id in self._sending:
                return {'error': 'Draft submission is in progress; wait before changing it.'}
            if any(draft[key] != value for key, value in changes.items()):
                draft.update(changes)
                self._revisions[draft_id] += 1
            return self._copy(draft)

    def delete(self, account, draft_id):
        with self._lock:
            draft = self._drafts.get(draft_id)
            if not draft or draft['account'] != account:
                return {'error': 'Draft not found.'}
            if draft_id in self._sending:
                return {'error': 'Draft submission is in progress; wait before deleting it.'}
            del self._drafts[draft_id]
            del self._revisions[draft_id]
            self._send_claims.pop(draft_id, None)
            return {'deleted': True}

    def snapshot_for_send(self, account, draft_id):
        with self._lock:
            draft = self._drafts.get(draft_id)
            if not draft or draft['account'] != account:
                return None
            revision = self._revisions[draft_id]
            if self._send_claims.get(draft_id) == revision:
                return None
            return self._copy(draft, private=True), revision

    def add_embedded(self, account, draft_id, metadata):
        with self._lock:
            draft = self._drafts.get(draft_id)
            if not draft or draft['account'] != account or draft_id in self._sending:
                return {'error': 'Draft not found.'}
            draft['attachments'].append(metadata)
            self._revisions[draft_id] += 1
            return self._copy(draft)

    def claim_for_send(self, account, draft_id, revision, deadline):
        """Atomically reserve one version before any external send attempt."""
        with self._lock:
            draft = self._drafts.get(draft_id)
            if (not draft or draft['account'] != account
                or self._revisions[draft_id] != revision
                or self._send_claims.get(draft_id) == revision
                or time.monotonic() >= deadline):
                return False
            self._send_claims[draft_id] = revision
            self._sending.add(draft_id)
            return True

    def finish_send(self, draft_id):
        with self._lock:
            self._sending.discard(draft_id)


def register_draft_tools(server: FastMCP, store=None):
    store = store or DraftStore()

    @server.tool()
    def create_draft(account: str, fields: dict) -> dict:
        """Create an unsent local draft. attachment_refs are trusted local paths; only metadata enters tool results."""
        return store.create(account, fields)

    @server.tool()
    def list_drafts(account: str, offset: int = 0, limit: int = 20) -> dict:
        """List process-local drafts for an account; pages may shift after deletions."""
        return store.list(account, offset, limit)

    @server.tool()
    def inspect_draft(account: str, draft_id: str) -> dict:
        """Inspect a process-local draft, including all recipients. Drafts are never sent by this tool."""
        return store.get(account, draft_id)

    @server.tool()
    def update_draft(account: str, draft_id: str, fields: dict) -> dict:
        """Update only specified fields. attachment_refs replace attachments after bounded local validation."""
        return store.update(account, draft_id, fields)

    @server.tool()
    def delete_draft(account: str, draft_id: str) -> dict:
        """Delete a process-local draft; does not affect mail on the server."""
        return store.delete(account, draft_id)

    return store
