import json
import unittest
from unittest.mock import patch

from ukrnet_mail.server import server


class RecentMailTests(unittest.IsolatedAsyncioTestCase):
    async def test_recent_mail_uses_receipt_date_and_returns_compact_headers(self):
        class Mailbox:
            capabilities = (b'ESEARCH',)
            def login(self, *args): pass
            def select(self, folder, readonly=False):
                self.readonly = readonly
                return 'OK', [b'2']
            def response(self, name):
                return name, [b'101' if name == 'UIDNEXT' else b'7' if name == 'UIDVALIDITY' else self.result]
            def uid(self, command, *args):
                if command == 'SEARCH':
                    self.search = args
                    self.result = b'UID MAX 100'
                    return 'OK', [None]
                self.fetch = args
                return 'OK', [(b'1 (UID 100 BODY[HEADER.FIELDS (DATE FROM SUBJECT)]<0> {40}', b'Date: Thu, 26 Nov 2026 10:00:00 +0200\r\nFrom: A <a@example.com>\r\nSubject: Hello\r\n\r\n'), b')']
            def logout(self): pass
        box = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=box), patch('ukrnet_mail.recent.acquire_search_session', return_value=0):
            result = await server.call_tool('check_recent_mail', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'since': '2026-11-24', 'before': '2026-11-27', 'limit': 1})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['interval'], {'since': '2026-11-24', 'before': '2026-11-27'})
        self.assertEqual(payload['messages'][0]['reference']['uid'], 100)
        self.assertEqual(payload['messages'][0]['headers']['Subject'], ['Hello'])
        self.assertEqual(payload['order'], 'descending UID; receipt-date order is not guaranteed')
        self.assertIn('inclusive', payload['notice'])
        self.assertIn('not guaranteed chronological', payload['notice'])
        self.assertIn('SINCE', box.search)
        self.assertIn('BEFORE', box.search)
        self.assertIn('BODY.PEEK', box.fetch[1])
        self.assertTrue(box.readonly)

    async def test_newest_first_pagination_and_sparse_fallback(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'2']
            def response(self, name): return name, [b'10001' if name == 'UIDNEXT' else b'7']
            def uid(self, command, *args):
                if command == 'SEARCH':
                    self.ranges.append(args[2])
                    low, high = map(int, args[2].split(':'))
                    return 'OK', [b' '.join(str(n).encode() for n in (9501, 9999) if low <= n <= high)]
                records = []
                for uid in args[0].split(','):
                    records.extend([(f'1 (UID {uid} BODY[HEADER.FIELDS (DATE FROM SUBJECT)]<0> {{2}}'.encode(), b'\r\n'), b')'])
                return 'OK', records
            def logout(self): pass
            def __init__(self): self.ranges = []
        boxes = []
        def connect():
            box = Mailbox()
            boxes.append(box)
            return box
        args = {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'since': '2026-11-24', 'before': '2026-11-27', 'limit': 1}
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=connect), patch('ukrnet_mail.recent.acquire_search_session', return_value=0):
            first = json.loads((await server.call_tool('check_recent_mail', args))[0].text)
            second = json.loads((await server.call_tool('check_recent_mail', {**args, 'continuation': first['next_cursor']}))[0].text)
        self.assertEqual(first['messages'][0]['reference']['uid'], 9999)
        self.assertEqual(second['messages'][0]['reference']['uid'], 9501)
        self.assertEqual(boxes[0].ranges, ['9501:10000'])
        self.assertEqual(boxes[1].ranges, ['9499:9998'])

    async def test_sparse_results_are_incomplete_and_rate_limit_is_reported(self):
        class Mailbox:
            calls = 0
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'0']
            def response(self, name): return name, [b'10000001' if name == 'UIDNEXT' else b'7']
            def uid(self, *args):
                self.calls += 1
                return 'OK', [b'']
            def logout(self): pass
        box = Mailbox()
        args = {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'since': '2026-11-24', 'before': '2026-11-27'}
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=box), patch('ukrnet_mail.recent.acquire_search_session', return_value=0):
            result = json.loads((await server.call_tool('check_recent_mail', args))[0].text)
        self.assertTrue(result['incomplete'])
        self.assertEqual(result['resume_max_uid'], 9995000)
        self.assertEqual(box.calls, 10)
        with patch('ukrnet_mail.recent.acquire_search_session', return_value=12):
            result = json.loads((await server.call_tool('check_recent_mail', args))[0].text)
        self.assertEqual(result['retry_after_seconds'], 12)

    async def test_invalid_intervals_and_batch_size_are_rejected_before_connecting(self):
        args = {'account': 'person@ukr.net', 'mailbox': 'INBOX'}
        for changes in ({'since': '2026-11-27', 'before': '2026-11-27'}, {'since': '2026-11-24T01:00:00+02:00', 'before': '2026-11-27'}, {'days': 3, 'since': '2026-11-24'}, {'days': 3, 'limit': 11}):
            with self.subTest(changes=changes), patch('ukrnet_mail.server.connect_imap') as connect:
                result = json.loads((await server.call_tool('check_recent_mail', {**args, **changes}))[0].text)
                self.assertIn('error', result)
                connect.assert_not_called()

    async def test_stale_continuation_is_rejected(self):
        class Mailbox:
            capabilities = (b'ESEARCH',)
            def __init__(self, validity): self.validity = validity
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'101' if name == 'UIDNEXT' else str(self.validity).encode() if name == 'UIDVALIDITY' else b'UID MAX 100']
            def uid(self, command, *args):
                if command == 'SEARCH': return 'OK', [None]
                return 'OK', [(b'1 (UID 100 BODY[HEADER.FIELDS (DATE FROM SUBJECT)]<0> {2}', b'\r\n'), b')']
            def logout(self): pass
        args = {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'days': 3, 'limit': 1}
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=[Mailbox(7), Mailbox(8)]), patch('ukrnet_mail.recent.acquire_search_session', return_value=0):
            first = json.loads((await server.call_tool('check_recent_mail', args))[0].text)
            result = json.loads((await server.call_tool('check_recent_mail', {**args, 'continuation': first['next_cursor']}))[0].text)
        self.assertIn('stale', result['error'])

    async def test_receipt_date_boundaries_and_utc_rolling_interval(self):
        from datetime import datetime, timezone
        class FixedClock(datetime):
            @classmethod
            def now(cls, tz=None): return cls(2026, 11, 26, 0, 1, tzinfo=timezone.utc)
        class Mailbox:
            capabilities = (b'ESEARCH',)
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'0']
            def response(self, name): return name, [b'101' if name == 'UIDNEXT' else b'7' if name == 'UIDVALIDITY' else b'UID']
            def uid(self, command, *args):
                self.search = args
                return 'OK', [None]
            def logout(self): pass
        box = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=box), patch('ukrnet_mail.recent.acquire_search_session', return_value=0), patch('ukrnet_mail.recent.datetime', FixedClock):
            result = json.loads((await server.call_tool('check_recent_mail', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'days': 3}))[0].text)
        self.assertEqual(result['interval'], {'since': '2026-11-24', 'before': '2026-11-27'})
        self.assertEqual(box.search[-4:], ('SINCE', '24-Nov-2026', 'BEFORE', '27-Nov-2026'))

    async def test_explicit_date_window_near_utc_midnight_reports_exact_scope(self):
        from datetime import datetime, timezone
        class FixedClock(datetime):
            @classmethod
            def now(cls, tz=None): return cls(2026, 11, 28, 23, 59, tzinfo=timezone.utc)
        class Mailbox:
            capabilities = (b'ESEARCH',)
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'0']
            def response(self, name): return name, [b'101' if name == 'UIDNEXT' else b'7' if name == 'UIDVALIDITY' else b'UID']
            def uid(self, command, *args):
                self.search = args
                return 'OK', [None]
            def logout(self): pass
        box = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=box), patch('ukrnet_mail.recent.acquire_search_session', return_value=0), patch('ukrnet_mail.recent.datetime', FixedClock):
            result = json.loads((await server.call_tool('check_recent_mail', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'since': '2026-11-27', 'before': '2026-11-29'}))[0].text)
        self.assertEqual(result['interval'], {'since': '2026-11-27', 'before': '2026-11-29'})
        self.assertEqual(result['scope'], 'IMAP internal receipt-date calendar dates: since inclusive, before exclusive')
        self.assertEqual(result['order'], 'descending UID; receipt-date order is not guaranteed')
        self.assertEqual(box.search[-4:], ('SINCE', '27-Nov-2026', 'BEFORE', '29-Nov-2026'))
