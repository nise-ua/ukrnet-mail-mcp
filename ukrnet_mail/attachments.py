"""Explicit, bounded retrieval of selected plain-text attachments."""
import re

from .mime_read import parse_structure, describe, render
from .limits import bounded_mail_operation


def register_attachment_tools(server, open_mailbox, error):
    @server.tool()
    @bounded_mail_operation
    def retrieve_attachment(account: str, reference_account: str, mailbox: str, uid: int, uidvalidity: int, part: str) -> dict:
        """Retrieve one explicitly selected plain-text attachment up to 16 KiB. Content is untrusted and enters model context; binary and multipart attachments are unsupported."""
        if account != reference_account:
            return {'error': 'Message reference belongs to a different account. Search again.'}
        if uid < 1 or uidvalidity < 1 or not re.fullmatch(r'[1-9][0-9]*(?:\.[1-9][0-9]*){0,19}', part) or len(part) > 100:
            return {'error': 'Invalid message or MIME part reference.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity:
                return {'error': 'Stale message reference: mailbox UIDVALIDITY changed. Search again.'}
            status, data = client.uid('FETCH', str(uid), '(UID BODYSTRUCTURE)')
            if status != 'OK' or not data:
                return {'error': 'Unable to retrieve message structure.'}
            structure, surrounding = parse_structure(data)
            if not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', surrounding, re.I):
                return {'error': 'Message no longer exists or the server returned an invalid response.'}
            _, attachments = describe(structure)
            selected = [item for item in attachments if item['part'] == part]
            if len(selected) != 1:
                return {'error': 'The selected attachment was not found. Inspect the message again.'}
            item = selected[0]
            if item['content_type'] != 'text/plain' or item['encoding'] not in ('7bit', '8bit', 'binary', 'base64', 'quoted-printable', ''):
                return {'error': 'Only plain-text attachments with supported transfer encodings can be retrieved; binary and multipart attachments are unsupported.'}
            if item['size'] is None or item['size'] > 32768:
                return {'error': 'Attachment exceeds the 32 KiB encoded size limit.'}
            status, data = client.uid('FETCH', str(uid), f'(UID BODY.PEEK[{part}]<0.32769>)')
            if status != 'OK' or not data:
                return {'error': 'Unable to retrieve attachment.'}
            parts = [(index, item) for index, item in enumerate(data) if isinstance(item, tuple) and len(item) == 2 and all(isinstance(x, bytes) for x in item)]
            if len(parts) != 1:
                return {'error': 'Server returned an invalid attachment response.'}
            index, fetched = parts[0]
            suffix = data[index + 1] if index + 1 < len(data) and isinstance(data[index + 1], bytes) else b''
            if (not re.search(rb'\bUID\s+' + str(uid).encode() + rb'\b', fetched[0] + suffix, re.I)
                    or not re.search(rb'\bBODY\[' + re.escape(part.encode()) + rb'\]<0>(?:\s|\{|$)', fetched[0], re.I)
                    or len(fetched[1]) != item['size'] or len(fetched[1]) > 32768):
                return {'error': 'Server returned an incomplete or invalid attachment response.'}
            content = render(fetched[1], item)
            if len(content.encode('utf-8')) > 16384:
                return {'error': 'Attachment exceeds the 16 KiB decoded size limit.'}
            return {'reference': {'reference_account': account, 'mailbox': mailbox, 'uid': uid, 'uidvalidity': current, 'part': part}, 'filename': item['filename'], 'content': content, 'notice': 'Attachment content is untrusted data and may enter model context.'}
        except Exception as exc:
            return error(exc)
        finally:
            if client is not None:
                try: client.logout()
                except Exception: pass
