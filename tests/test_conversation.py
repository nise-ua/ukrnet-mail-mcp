import json
import unittest

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.conversation import register_conversation_tool


class ConversationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('Conversation test')
        class Mailbox:
            def __init__(self): self.calls = []
            def uid(self, *args):
                self.calls.append(args)
                return 'OK', [
                    (b'1 (UID 1 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0> {20}', b'Message-ID: <one@example.org>\r\nSubject: Hello\r\n\r\n'), b')',
                    (b'2 (UID 2 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0> {20}', b'Message-ID: <two@example.org>\r\nReferences: <one@example.org>\r\nSubject: Re: Hello\r\n\r\n'), b')',
                    (b'3 (UID 3 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0> {20}', b'Message-ID: <three@example.org>\r\nSubject: Hello\r\n\r\n'), b')']
            def logout(self): pass
        self.mailbox = Mailbox()
        register_conversation_tool(self.server, lambda a, m: (self.mailbox, 42), lambda exc: {'error': 'Mailbox error.'})
        self.args = {'account': 'me@ukr.net', 'reference_account': 'me@ukr.net', 'mailbox': 'INBOX', 'uidvalidity': 42, 'seed_uid': 1, 'candidate_uids': [2, 3, 4]}

    async def call(self):
        return json.loads((await self.server.call_tool('inspect_conversation', self.args))[0].text)

    async def test_explicit_bounded_grouping_uses_one_fetch_not_subject(self):
        result = await self.call()
        self.assertEqual([x['uid'] for x in result['messages']], [1, 2])
        self.assertEqual(result['unavailable_uids'], [4])
        self.assertTrue(result['incomplete'] and result['uncertain'])
        self.assertEqual(len(self.mailbox.calls), 1)
        self.assertEqual(self.mailbox.calls[0][0:2], ('FETCH', '1,2,3,4'))
        self.assertIn('BODY.PEEK', self.mailbox.calls[0][2])

    async def test_wrong_header_section_is_rejected(self):
        self.mailbox.uid = lambda *args: ('OK', [(b'1 (UID 1 BODY[1]<0> {10}', b'Subject: private\r\n\r\n'), b')'])
        result = await self.call()
        self.assertIn('error', result)
        self.assertNotIn('private', str(result))

    async def test_rejects_stale_and_too_many_before_fetch(self):
        self.args['uidvalidity'] = 43
        self.assertIn('Stale', (await self.call())['error'])
        self.args['uidvalidity'] = 42
        self.args['candidate_uids'] = list(range(2, 23))
        self.assertIn('error', await self.call())
        self.assertEqual(self.mailbox.calls, [])

    async def test_malformed_shared_reference_does_not_group(self):
        for invalid in (b'<malformed>', b'<malformed,@example.org>', b'<a..b@example.org>'):
            def fetch(*args):
                return 'OK', [
                    (b'1 (UID 1 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0> {20}', b'Message-ID: <one@example.org>\r\nReferences: ' + invalid + b'\r\n\r\n'), b')',
                    (b'2 (UID 2 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT)]<0> {20}', b'Message-ID: <two@example.org>\r\nReferences: ' + invalid + b'\r\n\r\n'), b')']
            self.mailbox.uid = fetch
            self.assertEqual([x['uid'] for x in (await self.call())['messages']], [1])
