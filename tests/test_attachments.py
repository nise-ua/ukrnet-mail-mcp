import json
import unittest
from unittest.mock import patch
from ukrnet_mail.server import server

ARGS = {'account': 'person@ukr.net', 'reference_account': 'person@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123, 'part': '2'}

class AttachmentTests(unittest.IsolatedAsyncioTestCase):
    async def call(self, mailbox, **changes):
        args = {**ARGS, **changes}
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            return json.loads((await server.call_tool('retrieve_attachment', args))[0].text)

    async def test_retrieves_only_selected_small_text_attachment(self):
        class Mailbox:
            def __init__(self): self.requests = []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 4 1 NIL NIL NIL)("TEXT" "PLAIN" ("CHARSET" "UTF-8") NIL NIL "8BIT" 12 1 NIL ("ATTACHMENT" ("FILENAME" "note.txt")) NIL) "MIXED"))']
                return 'OK', [(b'1 (UID 5 BODY[2]<0> {12}', 'Привіт'.encode()), b')']
            def logout(self): pass
        mailbox = Mailbox()
        result = await self.call(mailbox)
        self.assertEqual(result['content'], 'Привіт')
        self.assertEqual(result['filename'], 'note.txt')
        self.assertIn('untrusted', result['notice'])
        self.assertEqual(len(mailbox.requests), 2)
        self.assertIn('BODY.PEEK[2]', mailbox.requests[1])

    async def test_rejects_response_from_a_different_mime_part(self):
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                if 'BODYSTRUCTURE' in request:
                    return 'OK', [b'1 (UID 5 BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 4 1 NIL NIL NIL)("TEXT" "PLAIN" NIL NIL NIL "7BIT" 6 1 NIL ("ATTACHMENT" NIL) NIL) "MIXED"))']
                return 'OK', [(b'1 (UID 5 BODY[1]<0> {6}', b'secret'), b')']
            def logout(self): pass
        result = await self.call(Mailbox())
        self.assertIn('error', result)
        self.assertNotIn('secret', str(result))

    async def test_rejects_binary_and_large_attachment_before_fetch(self):
        class Mailbox:
            def __init__(self, body): self.body, self.requests = body, []
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1']
            def response(self, name): return name, [b'123']
            def uid(self, command, uid, request):
                self.requests.append(request)
                return 'OK', [b'1 (UID 5 BODYSTRUCTURE (' + self.body + b'))']
            def logout(self): pass
        for body in (b'"APPLICATION" "PDF" NIL NIL NIL "BASE64" 50 NIL ("ATTACHMENT" NIL)', b'"TEXT" "PLAIN" NIL NIL NIL "8BIT" 40000 1 NIL ("ATTACHMENT" NIL)'):
            mailbox = Mailbox(body)
            result = await self.call(mailbox, part='1')
            self.assertIn('error', result)
            self.assertEqual(len(mailbox.requests), 1)

    async def test_reference_account_and_part_validation_precede_connection(self):
        with patch('ukrnet_mail.server.connect_imap') as connect:
            result = json.loads((await server.call_tool('retrieve_attachment', {**ARGS, 'part': '2] UID 3'}))[0].text)
            self.assertIn('error', result)
            connect.assert_not_called()
