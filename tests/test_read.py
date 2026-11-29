import base64
import json
import unittest
from unittest.mock import patch

from ukrnet_mail.server import server


class ReadTests(unittest.IsolatedAsyncioTestCase):
    async def test_rfc2231_named_inline_parts_are_not_read_implicitly(self):
        for parameter, expected in ((b'"FILENAME*" "utf-8\'\'private%20file.txt"', 'private file.txt'), (b'"FILENAME*0*" "utf-8\'\'private%20" "FILENAME*1*" "file.txt"', 'private file.txt')):
            class Mailbox:
                def login(self, *args): pass
                def select(self, *args, **kwargs): return 'OK', [b'1']
                def response(self, name): return name, [b'123']
                def uid(self, command, uid, request):
                    if 'BODYSTRUCTURE' not in request:
                        raise AssertionError('Named attachment content must not be fetched')
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE ("TEXT" "PLAIN" NIL NIL NIL "7BIT" 10 1 NIL ("INLINE" (' + parameter + b')) NIL))']
                def logout(self): pass
            with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
                result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
            payload = json.loads(result[0].text)
            self.assertEqual(payload['content'], '')
            self.assertEqual(payload['attachments'][0]['filename'], expected)

    async def test_large_line_wrapped_base64_returns_truncated_text(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE ("TEXT" "PLAIN" NIL NIL NIL "BASE64" 135100 2000 NIL NIL NIL))']
                return 'OK', [(b'1 (UID 5 BODY[1]<0> {65536}', base64.encodebytes(b'a' * 100000)[:65536]), b')']
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['content'], 'a' * 16000)
        self.assertTrue(payload['truncated'])

    async def test_reads_unicode_and_attachment_metadata_without_attachment_content(self):
        class Mailbox:
            def __init__(self): self.requests = []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE (("TEXT" "PLAIN" ("CHARSET" "UTF-8") NIL NIL "8BIT" 12 1 NIL NIL NIL)("APPLICATION" "PDF" ("NAME" "a.pdf") NIL NIL "BASE64" 999 NIL ("ATTACHMENT" ("FILENAME" "a.pdf")) NIL) "MIXED"))']
                return 'OK', [(b'1 (UID 5 BODY[1]<0> {12}', 'Привіт'.encode()), b')']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        result = json.loads(result[0].text)
        self.assertEqual(result['content'], 'Привіт')
        self.assertEqual(result['attachments'][0]['filename'], 'a.pdf')
        self.assertEqual(result['attachments'][0]['part'], '2')
        self.assertEqual(len(mailbox.requests), 2)
        self.assertIn('BODY.PEEK[1]', mailbox.requests[1])

    async def test_read_batches_headers_with_structure_for_shorter_workflow(self):
        headers = b'From: sender@example.org\r\nSubject: Batched\r\nMessage-ID: <one@example.org>\r\n\r\n'
        class Mailbox:
            def __init__(self): self.requests = []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [(b'1 (UID 5 BODYSTRUCTURE ("TEXT" "PLAIN" NIL NIL NIL "7BIT" 5 1 NIL NIL NIL) BODY[HEADER.FIELDS (DATE FROM TO CC SUBJECT MESSAGE-ID REFERENCES IN-REPLY-TO)]<0> {78}', headers), b')']
                return 'OK', [(b'1 (UID 5 BODY[1]<0> {5}', b'hello'), b')']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['headers']['Subject'], ['Batched'])
        self.assertEqual(payload['content'], 'hello')
        self.assertEqual(len(mailbox.requests), 2)
        self.assertIn('BODYSTRUCTURE BODY.PEEK[HEADER.FIELDS', mailbox.requests[0])

    async def test_html_is_inert_and_oversize_identified(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE ("TEXT" "HTML" ("CHARSET" "UTF-8") NIL NIL "8BIT" 999999 1 NIL NIL NIL))']
                return 'OK', [(b'1 (UID 5 BODY[1]<0> {70}', b'<p>Hello</p><script>bad()</script><img src="https://evil.test/x">'), b')']
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        result = json.loads(result[0].text)
        self.assertEqual(result['content'].strip(), 'Hello')
        self.assertTrue(result['truncated'])
        self.assertIn('untrusted', result['notice'].lower())

    async def test_multipart_attachment_children_are_not_fetched(self):
        class Mailbox:
            def __init__(self): self.requests = []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                return 'OK', [b'1 (UID 5 BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 6 1 NIL NIL NIL) "MIXED" NIL ("ATTACHMENT" ("FILENAME" "private.eml")) NIL))']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['content'], '')
        self.assertEqual(payload['attachments'][0]['filename'], 'private.eml')
        self.assertEqual(len(mailbox.requests), 1)

    async def test_embedded_message_is_attachment_and_never_fetched(self):
        class Mailbox:
            def __init__(self): self.requests = []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                return 'OK', [b'1 (UID 5 BODYSTRUCTURE ("MESSAGE" "RFC822" NIL NIL NIL "7BIT" 60 NIL ("TEXT" "PLAIN" NIL NIL NIL "7BIT" 6 1) 1 NIL ("ATTACHMENT" ("FILENAME" "nested.eml")) NIL))']
            def logout(self): pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['content'], '')
        self.assertEqual(payload['attachments'][0]['filename'], 'nested.eml')
        self.assertEqual(len(mailbox.requests), 1)

    async def test_read_rejects_response_from_a_different_mime_part(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 6 1 NIL NIL NIL)("TEXT" "PLAIN" NIL NIL NIL "7BIT" 6 1 NIL ("ATTACHMENT" NIL) NIL) "MIXED"))']
                return 'OK', [(b'1 (UID 5 BODY[2]<0> {6}', b'secret'), b')']
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        payload = json.loads(result[0].text)
        self.assertIn('error', payload)
        self.assertNotIn('secret', str(payload))

    async def test_stale_reference_does_not_fetch(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'124']
            def uid(self, *args): raise AssertionError('stale reference fetched')
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('read_message', {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123})
        self.assertIn('Stale', json.loads(result[0].text)['error'])
