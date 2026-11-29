"""Prepare a local reply from bounded selected-message headers, without sending."""
import re
from email import policy
from email.parser import BytesHeaderParser
from email.utils import getaddresses
from .limits import bounded_mail_operation
from .fetch_validation import header_section_matches
from .thread_ids import MESSAGE_ID as _MESSAGE_ID

_ADDRESS = re.compile(r'^[^\s@<>(),;:\[\]"\\]+@[^\s@<>(),;:\[\]"\\]+$')


def _addresses(headers, name):
    values = headers.get_all(name, [])
    addresses = []
    for _, address in getaddresses([str(value) for value in values]):
        if not _ADDRESS.fullmatch(address) or any(ord(c) < 32 or ord(c) == 127 for c in address):
            raise ValueError('Original message has invalid recipient or sender headers; choose recipients manually.')
        addresses.append(address)
    return addresses


def register_reply_tool(server, store, open_mailbox, error):
    @server.tool()
    @bounded_mail_operation
    def prepare_reply(account: str, reference_account: str, mailbox: str, uid: int, uidvalidity: int, body: str = '', reply_all: bool = False) -> dict:
        """Create an editable local reply draft from a selected message. Does not send; headers are untrusted."""
        if account != reference_account or uid < 1 or uidvalidity < 1:
            return {'error': 'Invalid message reference or account mismatch.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity:
                return {'error': 'Stale message reference: mailbox UIDVALIDITY changed. Search again.'}
            status, data = client.uid('FETCH', str(uid), '(UID BODY.PEEK[HEADER.FIELDS (FROM REPLY-TO TO CC SUBJECT MESSAGE-ID REFERENCES IN-REPLY-TO)]<0.16384>)')
            if status != 'OK' or not data:
                return {'error': 'Unable to retrieve reply headers.'}
            parts = [(i, x) for i, x in enumerate(data) if isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], bytes) and isinstance(x[1], bytes)]
            if len(parts) != 1:
                return {'error': 'Message no longer exists or the server returned an invalid response.'}
            i, part = parts[0]
            suffix = data[i + 1] if i + 1 < len(data) and isinstance(data[i + 1], bytes) else b''
            if (not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', part[0] + suffix, re.I)
                or not header_section_matches(part[0], (b'FROM', b'REPLY-TO', b'TO', b'CC', b'SUBJECT', b'MESSAGE-ID', b'REFERENCES', b'IN-REPLY-TO'))
                or len(part[1]) >= 16384):
                return {'error': 'Message headers are invalid or too large to prepare a safe reply.'}
            headers = BytesHeaderParser(policy=policy.default).parsebytes(part[1])
            recipients = _addresses(headers, 'Reply-To') if headers.get_all('Reply-To') else _addresses(headers, 'From')
            if not recipients:
                return {'error': 'Original message has no usable reply address.'}
            seen = set()
            def unique(addresses, exclude_self=False):
                result = []
                for address in addresses:
                    key = address.casefold()
                    if key not in seen and (not exclude_self or key != account.casefold()):
                        seen.add(key)
                        result.append(address)
                return result
            to = unique(recipients)
            cc = unique(_addresses(headers, 'To') + _addresses(headers, 'Cc'), True) if reply_all else []
            subject = str(headers.get('Subject', ''))
            if not re.match(r'^\s*re\s*:', subject, re.I):
                subject = 'Re: ' + subject
            message_ids = _MESSAGE_ID.findall(' '.join(str(v) for v in headers.get_all('Message-ID', [])))
            if len(message_ids) != 1:
                return {'error': 'Original message has no unique valid Message-ID for threading.'}
            message_id = message_ids[0]
            references = _MESSAGE_ID.findall(' '.join(str(v) for v in headers.get_all('References', [])))
            if not references:
                references = _MESSAGE_ID.findall(' '.join(str(v) for v in headers.get_all('In-Reply-To', [])))[:1]
            references = [x for x in references if x != message_id] + [message_id]
            while len(' '.join(references).encode('utf-8')) > 4096 and len(references) > 1:
                references.pop(0)
            if len(message_id.encode('utf-8')) > 998:
                return {'error': 'Original message ID is too long.'}
            return store.create(account, {'to': to, 'cc': cc, 'subject': subject, 'body': body}, {'in_reply_to': message_id, 'references': ' '.join(references)})
        except ValueError:
            return {'error': 'Original message has invalid reply headers; choose recipients manually.'}
        except Exception as exc:
            return error(exc)
        finally:
            if client is not None:
                try: client.logout()
                except Exception: pass
