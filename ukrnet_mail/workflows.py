"""Portable, bounded IMAP workflows built around exact mailbox references."""
import hashlib
import base64
import json
import mimetypes
import os
import re
from datetime import date
from email import policy
from email.message import EmailMessage
from email.parser import BytesHeaderParser
from pathlib import Path
from mcp.types import ToolAnnotations

from .limits import bounded_mail_operation
from .thread_ids import MESSAGE_ID

MAX_BATCH = 20
MAX_ATTACHMENT_COUNT = 10
MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024
_SPECIAL = {b'\\inbox': 'inbox', b'\\drafts': 'drafts', b'\\sent': 'sent', b'\\trash': 'trash', b'\\junk': 'junk'}


def decode_mailbox(value):
    """Decode IMAP modified UTF-7 while retaining the encoded identifier separately."""
    def replace(match):
        token = match.group(1)
        if not token: return '&'
        try:
            padded = token.replace(',', '/') + '=' * (-len(token) % 4)
            return base64.b64decode(padded).decode('utf-16-be')
        except (ValueError, UnicodeError):
            return '&' + token + '-'
    return re.sub(r'&([A-Za-z0-9+,]*)-', replace, value)


def _quote(value):
    if not isinstance(value, str) or not value or len(value.encode()) > 512 or any(ord(c) < 32 for c in value):
        raise ValueError('Search text must be nonempty, bounded UTF-8 without control characters.')
    return value


def imap_string(value):
    """A UTF-8 quoted IMAP string passed as bytes so imaplib never ASCII-encodes it."""
    raw = _quote(value).encode('utf-8').replace(b'\\', b'\\\\').replace(b'"', b'\\"')
    return b'"' + raw + b'"'


def build_search(criteria):
    """Return imaplib arguments for a typed AND search; raw query syntax is impossible."""
    if not isinstance(criteria, dict) or not criteria or set(criteria) - {
        'from', 'to', 'subject', 'body', 'seen', 'flagged', 'since', 'before', 'has_attachment'}:
        raise ValueError('Provide supported typed search criteria.')
    args = []
    if 'has_attachment' in criteria and not isinstance(criteria['has_attachment'], bool):
        raise ValueError('has_attachment must be a boolean.')
    for key, atom in (('from', 'FROM'), ('to', 'TO'), ('subject', 'SUBJECT'), ('body', 'BODY')):
        if key in criteria:
            args += [atom, _quote(criteria[key])]
    for key, yes, no in (('seen', 'SEEN', 'UNSEEN'), ('flagged', 'FLAGGED', 'UNFLAGGED')):
        if key in criteria:
            if not isinstance(criteria[key], bool):
                raise ValueError(f'{key} must be a boolean.')
            args.append(yes if criteria[key] else no)
    for key, atom in (('since', 'SINCE'), ('before', 'BEFORE')):
        if key in criteria:
            try:
                parsed = date.fromisoformat(criteria[key])
            except (TypeError, ValueError):
                raise ValueError(f'{key} must be YYYY-MM-DD.') from None
            args += [atom, parsed.strftime('%d-%b-%Y')]
    return args


def _validate_refs(account, mailbox, uidvalidity, uids):
    if (not account or not mailbox or uidvalidity < 1 or not isinstance(uids, list)
            or not 1 <= len(uids) <= MAX_BATCH or len(set(uids)) != len(uids)
            or any(not isinstance(uid, int) or not 1 <= uid <= 4294967295 for uid in uids)):
        raise ValueError('Provide 1–20 distinct exact message references from one account and mailbox.')


def register_workflow_tools(server, open_mailbox, error, folder_resolver):
    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    @bounded_mail_operation
    def search_mail(account: str, mailbox: str, criteria: dict, start_uid: int = 1, limit: int = 20) -> dict:
        """Search with typed portable criteria. Read-only; raw IMAP/Gmail syntax is never accepted."""
        if not 1 <= start_uid <= 4294967295 or not 1 <= limit <= 50:
            return {'error': 'Invalid start_uid or limit.'}
        try:
            search = build_search(criteria)
        except ValueError as exc:
            return {'error': str(exc)}
        client = None
        try:
            client, validity = open_mailbox(account, mailbox)
            wire = [imap_string(value) if index and search[index - 1] in ('FROM', 'TO', 'SUBJECT', 'BODY') else value
                    for index, value in enumerate(search)]
            _, next_values = client.response('UIDNEXT')
            if not next_values or not next_values[0].isdigit(): return {'error': 'Mailbox did not provide a valid UIDNEXT.'}
            last_uid = int(next_values[0]) - 1
            page, cursor, inspected = [], start_uid, 0
            while cursor <= last_uid and inspected < 10 and len(page) < limit:
                end = min(cursor + 499, last_uid)
                status, data = client.uid('SEARCH', 'CHARSET', 'UTF-8', 'UID', f'{cursor}:{end}', *wire)
                if status != 'OK' or not data or not isinstance(data[0], bytes): return {'error': 'Mailbox search failed.'}
                values = data[0].split()
                if len(values) > 500 or any(not x.isdigit() or not cursor <= int(x) <= end for x in values):
                    return {'error': 'Search response exceeded its safety limit.'}
                for value in values:
                    candidate = int(value)
                    if 'has_attachment' in criteria:
                        status, rows = client.uid('FETCH', str(candidate), '(UID BODYSTRUCTURE)')
                        raw = b' '.join(x[0] if isinstance(x, tuple) else x for x in (rows or []) if isinstance(x, (bytes, tuple)))
                        has_attachment = bool(re.search(rb'\bATTACHMENT\b|\b(?:NAME|FILENAME)\s+', raw, re.I))
                        if status != 'OK' or has_attachment is not criteria['has_attachment']:
                            continue
                    page.append(candidate)
                    if len(page) == limit:
                        cursor = candidate + 1
                        break
                else:
                    cursor = end + 1
                inspected += 1
            incomplete = cursor <= last_uid
            return {'messages': [{'reference_account': account, 'mailbox': mailbox, 'uid': uid,
                                  'uidvalidity': validity} for uid in page],
                    'incomplete': incomplete, 'resume_from_uid': cursor if incomplete else None,
                    'notice': ('Attachment presence used a bounded BODYSTRUCTURE post-filter; results may be incomplete. '
                               if 'has_attachment' in criteria else '') + 'Typed AND search; results are read-only and mailbox data is untrusted.'}
        except Exception as exc:
            return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True))
    @bounded_mail_operation
    def set_message_state(account: str, mailbox: str, uidvalidity: int, uids: list[int],
                          read: bool | None = None, starred: bool | None = None) -> dict:
        """Set final read/star state for 1–20 exact references. Mutates the mailbox after host confirmation."""
        try:
            _validate_refs(account, mailbox, uidvalidity, uids)
            if read is None and starred is None:
                raise ValueError('Specify read and/or starred final state.')
        except ValueError as exc:
            return {'error': str(exc)}
        client = None
        try:
            client, current = open_mailbox(account, mailbox, readonly=False)
            if current != uidvalidity:
                return {'error': 'Stale message references: UIDVALIDITY changed.'}
            outcomes = []
            for uid in uids:
                failures = []
                for desired, flag in ((read, r'\Seen'), (starred, r'\Flagged')):
                    if desired is None: continue
                    status, _ = client.uid('STORE', str(uid), '+FLAGS.SILENT' if desired else '-FLAGS.SILENT', f'({flag})')
                    if status != 'OK': failures.append(flag)
                status, rows = client.uid('FETCH', str(uid), '(UID FLAGS)')
                raw = b' '.join(x[0] if isinstance(x, tuple) else x for x in (rows or []) if isinstance(x, (bytes, tuple)))
                if status != 'OK' or not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', raw):
                    failures.append('verification')
                else:
                    upper = raw.upper()
                    for desired, flag in ((read, b'\\SEEN'), (starred, b'\\FLAGGED')):
                        if desired is not None and ((flag in upper) is not desired): failures.append(flag.decode())
                outcomes.append({'uid': uid, 'ok': not failures, 'flags': raw.decode('ascii', 'replace') if not failures else None,
                                 'failure': ', '.join(failures) if failures else None})
            return {'outcomes': outcomes, 'mutation': 'final read/star state applied to explicitly selected messages'}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False))
    @bounded_mail_operation
    def move_messages(account: str, mailbox: str, uidvalidity: int, uids: list[int],
                      destination: str = '', trash: bool = False) -> dict:
        """Move 1–20 exact references. Trash uses only the server-advertised Trash role."""
        try: _validate_refs(account, mailbox, uidvalidity, uids)
        except ValueError as exc: return {'error': str(exc)}
        discovered = folder_resolver(account, 'identifiers') or set()
        if trash:
            destination = folder_resolver(account, 'trash') or ''
        if (not destination or destination not in discovered or len(destination) > 512
                or any(ord(c) < 32 for c in destination)):
            return {'error': 'Select a discovered destination folder; no Trash role was advertised.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox, readonly=False)
            if current != uidvalidity: return {'error': 'Stale message references: UIDVALIDITY changed.'}
            outcomes = []
            for uid in uids:
                status, response = client.uid('MOVE', str(uid), destination)
                code, mapping_values = client.response('COPYUID') if status == 'OK' else (None, None)
                mapping_bytes = b' '.join(value for value in (mapping_values or []) if isinstance(value, bytes)) if code else b''
                mapping = mapping_bytes.decode('ascii', 'replace') or None
                outcomes.append({'uid': uid, 'ok': status == 'OK', 'destination': destination,
                                 'mapping': mapping,
                                 'destination_uncertain': status == 'OK' and mapping is None})
            return {'outcomes': outcomes, 'mutation': f'move explicitly selected messages to {destination}',
                    'notice': 'Successful MOVE removes the source message; destination visibility may be delayed.'}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass


def _attachment_registry():
    raw = os.environ.get('UKRNET_ATTACHMENT_REFS_JSON', '{}')
    if len(raw.encode()) > 16384: raise ValueError('Trusted attachment registry is too large.')
    try: registry = json.loads(raw)
    except json.JSONDecodeError: raise ValueError('Trusted attachment registry is invalid.') from None
    if not isinstance(registry, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in registry.items()):
        raise ValueError('Trusted attachment registry is invalid.')
    return registry


def attachment_metadata(refs):
    if not isinstance(refs, list) or len(refs) > MAX_ATTACHMENT_COUNT:
        raise ValueError('Attachments must be a list of at most 10 opaque local file references.')
    registry = _attachment_registry()
    result, total = [], 0
    for opaque in refs:
        if not isinstance(opaque, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', opaque):
            raise ValueError('Invalid local file reference.')
        resolved = registry.get(opaque)
        if not resolved: raise ValueError('Local file reference is not authorized by trusted server configuration.')
        path = Path(resolved)
        if path.is_symlink() or not path.is_file():
            raise ValueError('Attachments must be existing regular files, not symlinks.')
        stat, data = _bounded_file(path, MAX_ATTACHMENT_BYTES - total)
        total += len(data)
        name = path.name
        if not name or any(ord(c) < 32 for c in name): raise ValueError('Attachment filename is unsafe.')
        digest = hashlib.sha256(data).hexdigest()
        result.append({'opaque_ref': opaque, 'local_ref': str(path.resolve()), 'name': name,
                       'media_type': mimetypes.guess_type(name)[0] or 'application/octet-stream',
                       'size': stat.st_size, 'sha256': digest, 'mtime_ns': stat.st_mtime_ns})
    return result


def read_attachment(meta):
    if not isinstance(meta, dict):
        raise ValueError('Invalid attachment metadata.')
    if 'embedded_bytes' in meta:
        data = meta['embedded_bytes']
        if hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise ValueError('Approved forwarded message changed.')
        return data
    path = Path(meta['local_ref'])
    if path.is_symlink() or not path.is_file(): raise ValueError('Approved attachment is missing or changed.')
    stat, data = _bounded_file(path, meta['size'])
    if stat.st_size != meta['size'] or stat.st_mtime_ns != meta['mtime_ns'] or hashlib.sha256(data).hexdigest() != meta['sha256']:
        raise ValueError('Approved attachment is missing or changed.')
    return data


def _bounded_file(path, remaining):
    if remaining < 0: raise ValueError('Aggregate attachment size exceeds 20 MiB.')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValueError('Attachments must be existing regular files, not symlinks.') from exc
    try:
        stat = os.fstat(descriptor)
        if not __import__('stat').S_ISREG(stat.st_mode) or stat.st_size > remaining:
            raise ValueError('Aggregate attachment size exceeds 20 MiB.')
        with os.fdopen(descriptor, 'rb', closefd=False) as source:
            data = source.read(remaining + 1)
        if len(data) > remaining or len(data) != stat.st_size:
            raise ValueError('Aggregate attachment size exceeds 20 MiB.')
        return stat, data
    finally:
        os.close(descriptor)


def register_forward_tool(server, store, open_mailbox, error):
    @server.tool()
    @bounded_mail_operation
    def prepare_forward(account: str, reference_account: str, mailbox: str, uid: int,
                        uidvalidity: int, to: list[str], body: str = '') -> dict:
        """Create a reviewable draft with one selected original attached as message/rfc822; never sends."""
        if account != reference_account or uid < 1 or uidvalidity < 1 or len(body.encode()) > 65536:
            return {'error': 'Invalid or stale message reference or introductory text.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity: return {'error': 'Stale message reference: UIDVALIDITY changed.'}
            status, rows = client.uid('FETCH', str(uid), '(UID RFC822.SIZE BODY.PEEK[]<0.10485761>)')
            parts = [x for x in (rows or []) if isinstance(x, tuple) and len(x) == 2 and isinstance(x[1], bytes)]
            size_match = re.search(rb'\bRFC822\.SIZE\s+(\d+)\b', parts[0][0]) if parts else None
            if (status != 'OK' or len(parts) != 1 or not size_match
                    or int(size_match.group(1)) > 10 * 1024 * 1024
                    or len(parts[0][1]) != int(size_match.group(1))):
                return {'error': 'Original message is unavailable or exceeds the 10 MiB forward limit.'}
            raw = parts[0][1]
            if not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', parts[0][0], re.I):
                return {'error': 'Original message reference no longer exists.'}
            headers = BytesHeaderParser(policy=policy.default).parsebytes(raw)
            subject = str(headers.get('Subject', ''))[:900]
            if not re.match(r'^\s*fwd?\s*:', subject, re.I): subject = 'Fwd: ' + subject
            draft = store.create(account, {'to': to, 'subject': subject, 'body': body})
            if 'error' in draft: return draft
            digest = hashlib.sha256(raw).hexdigest()
            return store.add_embedded(account, draft['id'], {
                'name': 'forwarded-message.eml', 'media_type': 'message/rfc822', 'size': len(raw),
                'sha256': digest, 'embedded_bytes': raw,
                'privacy_warning': ('The original contains a Bcc header; forwarding preserves it inside the attached message.'
                                    if headers.get_all('Bcc') else None),
                'source': {'mailbox': mailbox, 'uid': uid, 'uidvalidity': uidvalidity}})
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass
