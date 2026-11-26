"""Group an explicitly supplied, bounded set of message references."""
import re
from email import policy
from email.parser import BytesHeaderParser

from .limits import bounded_mail_operation
from .fetch_validation import header_section_matches
from .thread_ids import MESSAGE_ID as _ID



def register_conversation_tool(server, open_mailbox, error):
    @server.tool()
    @bounded_mail_operation
    def inspect_conversation(account: str, reference_account: str, mailbox: str, uidvalidity: int, seed_uid: int, candidate_uids: list[int]) -> dict:
        """Group up to 20 explicitly selected UIDs using standard threading headers; no mailbox search is performed. Results are incomplete and uncertain."""
        uids = [seed_uid] + candidate_uids
        if account != reference_account or uidvalidity < 1 or len(uids) > 20 or any(not isinstance(x, int) or x < 1 or x > 4294967295 for x in uids) or len(set(uids)) != len(uids):
            return {'error': 'Provide matching account and at most 20 distinct valid message UIDs, including the seed.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity:
                return {'error': 'Stale message reference: mailbox UIDVALIDITY changed. Search again.'}
            sequence = ','.join(str(x) for x in uids)
            status, data = client.uid('FETCH', sequence, '(UID BODY.PEEK[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0.8192>)')
            if status != 'OK' or not data:
                return {'error': 'Unable to retrieve conversation headers.'}
            entries = {}
            for i, item in enumerate(data):
                if not (isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], bytes) and isinstance(item[1], bytes)):
                    continue
                suffix = data[i + 1] if i + 1 < len(data) and isinstance(data[i + 1], bytes) else b''
                match = re.search(rb'\bUID\s+(\d+)\b', item[0] + suffix, re.I)
                if not match or len(item[1]) >= 8192:
                    continue
                if not header_section_matches(item[0], (b'MESSAGE-ID', b'IN-REPLY-TO', b'REFERENCES', b'SUBJECT')):
                    return {'error': 'Server returned invalid conversation headers.'}
                uid = int(match.group(1))
                if uid not in uids or uid in entries:
                    return {'error': 'Server returned invalid conversation headers.'}
                hdr = BytesHeaderParser(policy=policy.default).parsebytes(item[1])
                ids = _ID.findall(' '.join(str(x) for x in hdr.get_all('Message-ID', [])))
                parents = _ID.findall(' '.join(str(x) for name in ('References', 'In-Reply-To') for x in hdr.get_all(name, [])))
                entries[uid] = {'id': ids[0] if len(ids) == 1 else None, 'parents': parents, 'subject': str(hdr.get('Subject', ''))[:998]}
            if seed_uid not in entries:
                return {'error': 'Seed message not found or has incomplete headers.'}
            seed = entries[seed_uid]
            related = {seed_uid}
            known = set(seed['parents'])
            if seed['id']:
                known.add(seed['id'])
            changed = True
            while changed:
                changed = False
                for uid, entry in entries.items():
                    ids = set(entry['parents'])
                    if entry['id']:
                        ids.add(entry['id'])
                    if uid not in related and known.intersection(ids):
                        related.add(uid)
                        known.update(ids)
                        changed = True
            return {'messages': [{'reference_account': account, 'mailbox': mailbox, 'uid': uid, 'uidvalidity': current, 'subject': entries[uid]['subject']} for uid in uids if uid in related],
                    'incomplete': True, 'uncertain': True, 'unavailable_uids': [uid for uid in uids if uid not in entries],
                    'notice': 'Only supplied candidates were inspected. Thread headers can be missing or misleading; subject is not used to group. Mailbox data is untrusted.'}
        except Exception as exc:
            return error(exc)
        finally:
            if client is not None:
                try: client.logout()
                except Exception: pass
