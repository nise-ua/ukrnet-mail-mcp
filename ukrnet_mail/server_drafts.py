"""Bounded, server-backed IMAP draft synchronization."""
import re
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import make_msgid
from mcp.types import ToolAnnotations

from .limits import bounded_mail_operation


def _message(account, fields):
    allowed = {'to', 'cc', 'bcc', 'subject', 'body', 'in_reply_to', 'references'}
    if not isinstance(fields, dict) or set(fields) - allowed:
        raise ValueError('Unsupported draft field.')
    body = fields.get('body', '') or ''
    if not isinstance(body, str) or len(body.encode()) > 65536: raise ValueError('Draft body is too large.')
    msg = EmailMessage(); msg['From'] = account; msg['Message-ID'] = make_msgid(domain='ukr.net')
    for key in ('to', 'cc', 'bcc'):
        values = fields.get(key, []) or []
        if not isinstance(values, list) or len(values) > 50 or any('\r' in x or '\n' in x for x in values):
            raise ValueError('Invalid draft recipients.')
        if values: msg[key.title()] = ', '.join(values)
    subject = fields.get('subject', '') or ''
    if not isinstance(subject, str) or '\r' in subject or '\n' in subject or len(subject.encode()) > 998:
        raise ValueError('Invalid draft subject.')
    msg['Subject'] = subject
    for key, header in (('in_reply_to', 'In-Reply-To'), ('references', 'References')):
        if fields.get(key): msg[header] = fields[key]
    msg.set_content(body)
    return msg


def _append_ref(client, account, mailbox, message, uidvalidity=None):
    status, data = client.append(mailbox, '(\\Draft)', None, message.as_bytes(policy=policy.SMTP))
    if status != 'OK': return {'error': 'Draft append failed; no success is claimed.'}
    code, values = client.response('APPENDUID')
    blob = b' '.join(value for value in (values or []) if isinstance(value, bytes)) if code else b''
    match = re.search(rb'(\d+)\s+(\d+)', blob)
    if not match:
        message_id = str(message.get('Message-ID', ''))
        status, found = client.uid('SEARCH', None, 'HEADER', 'Message-ID', '"' + message_id.replace('"', '\\"') + '"')
        uids = found[0].split() if status == 'OK' and found and isinstance(found[0], bytes) else []
        if len(uids) != 1 or not uids[0].isdigit() or not uidvalidity:
            return {'error': 'Draft append may have succeeded but no unique stable reference was resolved; inspect Drafts before retrying.',
                    'outcome_uncertain': True}
        return {'reference_account': account, 'mailbox': mailbox, 'uidvalidity': uidvalidity, 'uid': int(uids[0]),
                'uidplus_mapping': False}
    return {'reference_account': account, 'mailbox': mailbox, 'uidvalidity': int(match.group(1)), 'uid': int(match.group(2))}


def _existing_fields(client, uid):
    status, rows = client.uid('FETCH', str(uid), '(UID FLAGS BODY.PEEK[]<0.131072>)')
    parts = [x for x in (rows or []) if isinstance(x, tuple) and len(x) == 2]
    metadata = parts[0][0] if parts else b''
    if (status != 'OK' or len(parts) != 1 or len(parts[0][1]) >= 131072
            or not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', metadata)
            or b'\\DRAFT' not in metadata.upper()):
        raise ValueError('Existing draft is unavailable or too large to replace.')
    msg = BytesParser(policy=policy.default).parsebytes(parts[0][1])
    body = msg.get_body(preferencelist=('plain',))
    return {'to': [str(x) for x in msg.get_all('To', [])], 'cc': [str(x) for x in msg.get_all('Cc', [])],
            'bcc': [str(x) for x in msg.get_all('Bcc', [])], 'subject': str(msg.get('Subject', '')),
            'body': body.get_content() if body else (msg.get_content() if not msg.is_multipart() else ''),
            'in_reply_to': str(msg.get('In-Reply-To', '')),
            'references': str(msg.get('References', ''))}


def _is_exact_draft(client, uid):
    status, rows = client.uid('FETCH', str(uid), '(UID FLAGS)')
    raw = b' '.join(x[0] if isinstance(x, tuple) else x for x in (rows or []) if isinstance(x, (bytes, tuple)))
    return status == 'OK' and bool(re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', raw)) and b'\\DRAFT' in raw.upper()


def register_server_draft_tools(server, open_mailbox, error, folder_resolver):
    def drafts_folder(account): return folder_resolver(account, 'drafts')

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False))
    @bounded_mail_operation
    def create_server_draft(account: str, fields: dict) -> dict:
        """Append a server-backed draft to the advertised Drafts folder."""
        mailbox = drafts_folder(account)
        if not mailbox: return {'error': 'List folders first; no validated Drafts role is available.'}
        try: message = _message(account, fields)
        except (ValueError, TypeError) as exc: return {'error': str(exc)}
        client = None
        try:
            client, validity = open_mailbox(account, mailbox, readonly=False)
            ref = _append_ref(client, account, mailbox, message, validity)
            return {'storage': 'server-backed', 'reference': ref, 'subject': str(message['Subject'])} if 'error' not in ref else ref
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    @bounded_mail_operation
    def list_server_drafts(account: str, limit: int = 20) -> dict:
        """List exact references for at most 50 drafts in the advertised Drafts folder."""
        mailbox = drafts_folder(account)
        if not mailbox or not 1 <= limit <= 50: return {'error': 'No Drafts role or invalid limit.'}
        client = None
        try:
            client, validity = open_mailbox(account, mailbox)
            status, data = client.uid('SEARCH', None, 'DRAFT')
            if status != 'OK' or not data or not isinstance(data[0], bytes): return {'error': 'Unable to list server drafts.'}
            uids = [int(x) for x in data[0].split() if x.isdigit()][-limit:]
            return {'storage': 'server-backed', 'drafts': [{'reference_account': account, 'mailbox': mailbox,
                    'uid': uid, 'uidvalidity': validity} for uid in uids], 'incomplete': len(data[0].split()) > limit}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    @bounded_mail_operation
    def inspect_server_draft(account: str, mailbox: str, uid: int, uidvalidity: int) -> dict:
        """Inspect one exact server-backed draft, bounded to 128 KiB."""
        if mailbox != drafts_folder(account): return {'error': 'Reference is not in the advertised Drafts folder.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity: return {'error': 'Stale draft reference.'}
            status, rows = client.uid('FETCH', str(uid), '(UID FLAGS BODY.PEEK[]<0.131072>)')
            parts = [x for x in (rows or []) if isinstance(x, tuple) and len(x) == 2]
            metadata = parts[0][0] if parts else b''
            if (status != 'OK' or len(parts) != 1 or len(parts[0][1]) >= 131072
                    or not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', metadata)
                    or b'\\DRAFT' not in metadata.upper()):
                return {'error': 'Draft unavailable or too large.'}
            msg = BytesParser(policy=policy.default).parsebytes(parts[0][1])
            body = msg.get_body(preferencelist=('plain',))
            text = body.get_content() if body else (msg.get_content() if not msg.is_multipart() else '')
            return {'storage': 'server-backed', 'reference': {'reference_account': account, 'mailbox': mailbox,
                    'uid': uid, 'uidvalidity': current}, 'to': [str(x) for x in msg.get_all('To', [])],
                    'cc': [str(x) for x in msg.get_all('Cc', [])], 'bcc': [str(x) for x in msg.get_all('Bcc', [])],
                    'subject': str(msg.get('Subject', '')), 'body': text[:65536]}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False))
    @bounded_mail_operation
    def replace_server_draft(account: str, mailbox: str, uid: int, uidvalidity: int, fields: dict) -> dict:
        """Append replacement, then remove the exact old draft; reports non-atomic partial outcomes."""
        if mailbox != drafts_folder(account): return {'error': 'Reference is not in the advertised Drafts folder.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox, readonly=False)
            if current != uidvalidity: return {'error': 'Stale draft reference.'}
            existing = _existing_fields(client, uid)
            existing.update(fields)
            message = _message(account, existing)
            replacement = _append_ref(client, account, mailbox, message, current)
            if 'error' in replacement: return replacement
            status, _ = client.uid('STORE', str(uid), '+FLAGS.SILENT', '(\\Deleted)')
            expunge, _ = client.uid('EXPUNGE', str(uid)) if status == 'OK' else ('NO', None)
            return {'storage': 'server-backed', 'reference': replacement, 'replaced_uid': uid,
                    'old_removed': status == 'OK' and expunge == 'OK', 'atomic': False,
                    'outcome_uncertain': status != 'OK' or expunge != 'OK'}
        except ValueError as exc: return {'error': str(exc)}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False))
    @bounded_mail_operation
    def delete_server_draft(account: str, mailbox: str, uid: int, uidvalidity: int) -> dict:
        """Delete only one exact fresh server-backed draft reference."""
        if mailbox != drafts_folder(account): return {'error': 'Reference is not in the advertised Drafts folder.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox, readonly=False)
            if current != uidvalidity: return {'error': 'Stale draft reference.'}
            if not _is_exact_draft(client, uid): return {'error': 'Exact reference is not an existing draft; nothing was deleted.'}
            status, _ = client.uid('STORE', str(uid), '+FLAGS.SILENT', '(\\Deleted)')
            expunge, _ = client.uid('EXPUNGE', str(uid)) if status == 'OK' else ('NO', None)
            return {'deleted': status == 'OK' and expunge == 'OK', 'uid': uid,
                    'outcome_uncertain': status != 'OK' or expunge != 'OK'}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass
