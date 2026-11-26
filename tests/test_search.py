import unittest
import json
from unittest.mock import patch

from ukrnet_mail.server import server


class SearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_returns_bounded_references_and_readonly_mailbox(self):
        class Mailbox:
            def login(self, account, password): pass
            def select(self, folder, readonly=False):
                self.readonly = readonly
                return 'OK', [b'3']
            def response(self, name): return name, [b'10' if name == 'UIDNEXT' else b'123']
            def uid(self, command, *args): return 'OK', [b'1 5 9']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('search_messages', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'limit': 2})
        self.assertTrue(mailbox.readonly)
        payload = json.loads(result[0].text)
        self.assertEqual(payload['messages'], [{'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 1, 'uidvalidity': 123}, {'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123}])
        self.assertEqual(payload['next_uid'], 6)

    async def test_inspection_rejects_stale_reference_before_fetch(self):
        class Mailbox:
            def login(self, account, password): pass
            def select(self, folder, readonly=False): return 'OK', [b'1']
            def response(self, name): return name, [b'124']
            def uid(self, *args): raise AssertionError('must not fetch stale reference')
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('inspect_headers', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123, 'reference_account': 'person@ukr.net'})
        self.assertIn('Stale message reference', str(result))

    async def test_inspects_unicode_headers_using_peek(self):
        class Mailbox:
            def login(self, account, password): pass
            def select(self, folder, readonly=False): return 'OK', [b'1']
            def response(self, name): return name, [b'10' if name == 'UIDNEXT' else b'123']
            def uid(self, command, uid, request):
                self.request = request
                return 'OK', [(b'1 (UID 5 BODY[HEADER.FIELDS] {38}', b'Subject: =?UTF-8?B?0J/RgNC40LLRltGC?=\r\n\r\n'), b')']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('inspect_headers', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123, 'reference_account': 'person@ukr.net'})
        self.assertIn('Привіт', str(result))
        self.assertIn('BODY.PEEK', mailbox.request)

    async def test_exception_content_is_redacted(self):
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=ValueError('secret message content')):
            result = await server.call_tool('search_messages', {'account': 'person@ukr.net', 'mailbox': 'INBOX'})
        self.assertNotIn('secret', str(result))

    async def test_text_search_sends_charset_and_utf8_literal(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'10' if name == 'UIDNEXT' else b'123']
            def uid(self, *args):
                self.search_args = args
                self.search_literal = self.literal
                return 'OK', [b'5']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            await server.call_tool('search_messages', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'field': 'subject', 'query': 'Привіт'})
        self.assertEqual(mailbox.search_args, ('SEARCH', 'CHARSET', 'UTF-8', 'UID', '1:9', 'SUBJECT'))
        self.assertEqual(mailbox.search_literal, 'Привіт'.encode())

    async def test_inspection_accepts_uid_after_header_literal(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'10' if name == 'UIDNEXT' else b'123']
            def uid(self, *args):
                return 'OK', [(b'1 (BODY[HEADER.FIELDS] {17}', b'Subject: hello\r\n\r\n'), b' UID 5)']
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('inspect_headers', {'account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123, 'reference_account': 'person@ukr.net'})
        self.assertEqual(json.loads(result[0].text)['headers']['Subject'], ['hello'])

    async def test_inspection_rejects_reference_from_another_account(self):
        with patch('ukrnet_mail.server.connect_imap') as connect:
            result = await server.call_tool('inspect_headers', {'account': 'other@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        self.assertIn('account', json.loads(result[0].text)['error'])
        connect.assert_not_called()

    async def test_search_empty_window_returns_cursor_for_later_matches(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'1001' if name == 'UIDNEXT' else b'123']
            def uid(self, *args):
                self.args = args
                return 'OK', [b'']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('search_messages', {'account': 'person@ukr.net', 'mailbox': 'INBOX'})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['messages'], [])
        self.assertEqual(payload['next_uid'], 501)
        self.assertEqual(mailbox.args, ('SEARCH', None, 'UID', '1:500', 'ALL'))
