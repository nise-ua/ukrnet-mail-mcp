"""Bounded IMAP search strategies; returned mailbox data is untrusted."""

import re


WINDOW_SIZE = 500
MAX_WINDOWS = 10
MAX_ESEARCH_RESULTS = 10


def search_page(client, field, query, start_uid, last_uid, limit):
    """Return (UIDs, continuation, incomplete), using bounded wire responses.

    ESEARCH MIN finds sparse matches without downloading all matching UIDs.
    Servers without ESEARCH scan at most ten small UID windows per call.
    """
    if start_uid > last_uid:
        return [], None, False
    if b'ESEARCH' in getattr(client, 'capabilities', ()):
        found = []
        cursor = start_uid
        while len(found) < min(limit, MAX_ESEARCH_RESULTS) and cursor <= last_uid:
            args = ['SEARCH', 'RETURN', '(MIN)']
            if query:
                args += ['CHARSET', 'UTF-8']
            args += ['UID', f'{cursor}:{last_uid}', field]
            if query:
                client.literal = query.encode('utf-8')
            status, _ = client.uid(*args)
            _, response = client.response('ESEARCH')
            if status != 'OK' or not response or not isinstance(response[0], bytes):
                raise ValueError('Invalid ESEARCH response')
            result = response[0]
            if not re.search(rb'\bUID\b', result, re.I):
                raise ValueError('Invalid ESEARCH response')
            match = re.search(rb'\bMIN\s+(\d+)\b', result, re.I)
            if not match:
                if re.search(rb'\b(?:ALL|MAX|COUNT)\b', result, re.I):
                    raise ValueError('Invalid ESEARCH response')
                return found, None, False
            uid = int(match.group(1))
            if not cursor <= uid <= last_uid:
                raise ValueError('Invalid ESEARCH UID')
            found.append(uid)
            cursor = uid + 1
        return found, cursor if cursor <= last_uid else None, False

    found = []
    cursor = start_uid
    for _ in range(MAX_WINDOWS):
        end_uid = min(cursor + WINDOW_SIZE - 1, last_uid)
        args = ['SEARCH']
        if query:
            client.literal = query.encode('utf-8')
            args += ['CHARSET', 'UTF-8']
        else:
            args.append(None)
        args += ['UID', f'{cursor}:{end_uid}', field]
        status, data = client.uid(*args)
        if status != 'OK' or not data or not isinstance(data[0], bytes):
            raise ValueError('Invalid SEARCH response')
        ids = data[0].split()
        if (len(ids) > WINDOW_SIZE or any(not value.isdigit() or not cursor <= int(value) <= end_uid for value in ids)
                or ids != sorted(set(ids), key=int)):
            raise ValueError('Invalid SEARCH response')
        available = limit - len(found)
        found.extend(int(value) for value in ids[:available])
        if len(ids) > available:
            return found, found[-1] + 1, False
        cursor = end_uid + 1
        if cursor > last_uid:
            return found, None, False
        if len(found) == limit:
            return found, cursor, False
    # Do not supply an automatic continuation through arbitrarily sparse ranges.
    return found, cursor, True
