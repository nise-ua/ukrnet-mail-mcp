"""Group an explicitly supplied, bounded set of message references."""
import re
from datetime import timedelta
from email import policy
from email.parser import BytesHeaderParser
from email.utils import parsedate_to_datetime

from .limits import bounded_mail_operation
from .fetch_validation import header_section_matches
from .thread_ids import MESSAGE_ID as _ID
from .workflows import imap_string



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

    @server.tool()
    @bounded_mail_operation
    def discover_conversation(account: str, reference_account: str, mailbox: str,
                              uid: int, uidvalidity: int, limit: int = 20) -> dict:
        """Discover bounded same-folder candidates, then group only by Message-ID threading evidence."""
        if account != reference_account or uid < 1 or uidvalidity < 1 or not 2 <= limit <= 20:
            return {'error': 'Provide one exact message reference and a limit from 2 to 20.'}
        client = None
        try:
            client, current = open_mailbox(account, mailbox)
            if current != uidvalidity: return {'error': 'Stale message reference: UIDVALIDITY changed.'}
            section = '(UID BODY.PEEK[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0.8192>)'
            status, rows = client.uid('FETCH', str(uid), section)
            parts = [x for x in (rows or []) if isinstance(x, tuple) and len(x) == 2]
            if status != 'OK' or len(parts) != 1: return {'error': 'Seed message is unavailable.'}
            seed_headers = BytesHeaderParser(policy=policy.default).parsebytes(parts[0][1])
            seed_ids = _ID.findall(' '.join(str(x) for x in seed_headers.get_all('Message-ID', [])))
            parent_ids = _ID.findall(' '.join(str(x) for name in ('References', 'In-Reply-To') for x in seed_headers.get_all(name, [])))
            evidence = (seed_ids[:1] + parent_ids)[-10:]
            if not evidence:
                return {'messages': [{'reference_account': account, 'mailbox': mailbox, 'uid': uid, 'uidvalidity': current}],
                        'incomplete': True, 'uncertain': True, 'missing_evidence': ['Message-ID and parent headers'],
                        'searched_scope': {'mailbox': mailbox, 'candidate_limit': limit}}
            candidates = {uid}
            first_uid, last_uid = max(1, uid - 2500), min(4294967295, uid + 2500)
            windows = [(start, min(start + 499, last_uid)) for start in range(first_uid, last_uid + 1, 500)]
            for message_id in evidence:
                if len(candidates) >= limit: break
                for start, end in windows:
                    status, found = client.uid('SEARCH', 'CHARSET', 'UTF-8', 'UID', f'{start}:{end}', 'OR',
                                               'HEADER', 'References', imap_string(message_id),
                                               'HEADER', 'In-Reply-To', imap_string(message_id))
                    values = found[0].split() if status == 'OK' and found and isinstance(found[0], bytes) else []
                    if len(values) > 500 or any(not x.isdigit() or not start <= int(x) <= end for x in values):
                        return {'error': 'Conversation candidate search exceeded its safety limit.'}
                    candidates.update(int(x) for x in values)
                    if len(candidates) >= limit: break
            subject = re.sub(r'^\s*(?:(?:re|fw|fwd)\s*:\s*)+', '', str(seed_headers.get('Subject', '')), flags=re.I).strip()
            try:
                sent = parsedate_to_datetime(str(seed_headers.get('Date', '')))
            except (TypeError, ValueError):
                sent = None
            if subject and sent and len(candidates) < limit:
                for start, end in windows:
                    status, found = client.uid('SEARCH', 'CHARSET', 'UTF-8', 'UID', f'{start}:{end}',
                                               'SUBJECT', imap_string(subject),
                                               'SENTSINCE', (sent - timedelta(days=30)).strftime('%d-%b-%Y'),
                                               'SENTBEFORE', (sent + timedelta(days=31)).strftime('%d-%b-%Y'))
                    values = found[0].split() if status == 'OK' and found and isinstance(found[0], bytes) else []
                    if len(values) > 500 or any(not x.isdigit() or not start <= int(x) <= end for x in values):
                        return {'error': 'Conversation candidate search exceeded its safety limit.'}
                    candidates.update(int(x) for x in values)
                    if len(candidates) >= limit: break
            candidates = sorted(candidates)[:limit]
            status, rows = client.uid('FETCH', ','.join(map(str, candidates)), section)
            entries = {}
            for item in rows or []:
                if not (isinstance(item, tuple) and len(item) == 2): continue
                match = re.search(rb'\bUID\s+(\d+)\b', item[0], re.I)
                if not match: continue
                hdr = BytesHeaderParser(policy=policy.default).parsebytes(item[1])
                ids = _ID.findall(' '.join(str(x) for x in hdr.get_all('Message-ID', [])))
                parents = _ID.findall(' '.join(str(x) for n in ('References', 'In-Reply-To') for x in hdr.get_all(n, [])))
                entries[int(match.group(1))] = (ids[0] if len(ids) == 1 else None, parents)
            id_counts = {}
            for mid, _ in entries.values():
                if mid: id_counts[mid] = id_counts.get(mid, 0) + 1
            duplicate_ids = {mid for mid, count in id_counts.items() if count > 1}
            known = set(evidence) - duplicate_ids; related = {uid}; changed = True
            while changed:
                changed = False
                for candidate, (mid, parents) in entries.items():
                    if mid in duplicate_ids: mid = None
                    ids = set(parents + ([mid] if mid else []))
                    if candidate not in related and ids & known:
                        related.add(candidate); known.update(ids); changed = True
            return {'messages': [{'reference_account': account, 'mailbox': mailbox, 'uid': x, 'uidvalidity': current}
                                 for x in sorted(related)],
                    'searched_scope': {'mailbox': mailbox, 'uid_start': first_uid, 'uid_end': last_uid,
                                       'date_start': ((sent - timedelta(days=30)).date().isoformat() if sent else None),
                                       'date_before': ((sent + timedelta(days=31)).date().isoformat() if sent else None),
                                       'threading_evidence_limit': 10, 'candidate_limit': limit,
                                       'candidate_count': len(candidates)},
                    'incomplete': True, 'uncertain': any(not entries.get(x, (None,))[0] for x in related),
                    'missing_evidence': ([x for x in candidates if x not in entries]
                                         + (['duplicate_message_ids'] if duplicate_ids else [])),
                    'notice': 'Subject and proximity never establish membership; only standard threading headers do.'}
        except Exception as exc: return error(exc)
        finally:
            if client:
                try: client.logout()
                except Exception: pass
