import json
import unittest

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.drafts import register_draft_tools
from ukrnet_mail.reply import register_reply_tool


class Mailbox:
    def __init__(self, headers): self.headers = headers; self.request = None
    def uid(self, cmd, uid, request):
        self.request = request
        return 'OK', [(b'1 (UID 5 BODY[HEADER.FIELDS (FROM REPLY-TO TO CC SUBJECT MESSAGE-ID REFERENCES IN-REPLY-TO)]<0> {10}', self.headers), b')']
    def logout(self): pass


class ReplyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('Reply test')
        self.store = register_draft_tools(self.server)
        self.mailbox = Mailbox(b'From: sender@example.org\r\nReply-To: reply@example.org\r\nTo: me@ukr.net, other@example.org\r\nCc: other@example.org, cc@example.org\r\nSubject: =?utf-8?b?0J/RgNC40LLRltGC?=\r\nMessage-ID: <original@example.org>\r\nReferences: <earlier@example.org>\r\n\r\n')
        register_reply_tool(self.server, self.store, lambda account, mailbox: (self.mailbox, 123), lambda exc: {'error': 'Mailbox operation failed.'})
        self.args = {'account': 'me@ukr.net', 'reference_account': 'me@ukr.net', 'mailbox': 'INBOX', 'uid': 5, 'uidvalidity': 123}

    async def call(self, name, **args):
        return json.loads((await self.server.call_tool(name, args))[0].text)

    async def test_reply_all_threading_and_editing(self):
        reply = await self.call('prepare_reply', **self.args, body='Дякую', reply_all=True)
        self.assertEqual(reply['to'], ['reply@example.org'])
        self.assertEqual(reply['cc'], ['other@example.org', 'cc@example.org'])
        self.assertEqual(reply['subject'], 'Re: Привіт')
        self.assertEqual(reply['body'], 'Дякую')
        self.assertEqual(reply['in_reply_to'], '<original@example.org>')
        self.assertEqual(reply['references'], '<earlier@example.org> <original@example.org>')
        self.assertIn('BODY.PEEK', self.mailbox.request)
        changed = await self.call('update_draft', account='me@ukr.net', draft_id=reply['id'], fields={'body': 'новий текст'})
        self.assertEqual(changed['in_reply_to'], '<original@example.org>')
        self.assertEqual(changed['body'], 'новий текст')

    async def test_wrong_header_section_does_not_create_draft(self):
        self.mailbox.uid = lambda *args: ('OK', [(b'1 (UID 5 BODY[1]<0> {10}', self.mailbox.headers), b')'])
        result = await self.call('prepare_reply', **self.args)
        self.assertIn('error', result)
        self.assertEqual((await self.call('list_drafts', account='me@ukr.net'))['drafts'], [])

    async def test_stale_or_wrong_account_fails(self):
        self.args['uidvalidity'] = 99
        self.assertIn('Stale', (await self.call('prepare_reply', **self.args))['error'])
        self.args['reference_account'] = 'other@ukr.net'
        self.assertIn('error', await self.call('prepare_reply', **self.args))

    async def test_invalid_or_truncated_headers_do_not_create_drafts(self):
        self.mailbox.headers = b'From: sender@example.org\r\nSubject: bad\r\n\r\n'
        self.assertIn('error', await self.call('prepare_reply', **self.args))
        self.mailbox.headers = b'x' * 16384
        self.assertIn('error', await self.call('prepare_reply', **self.args))
        drafts = await self.call('list_drafts', account='me@ukr.net')
        self.assertEqual(drafts['drafts'], [])

    async def test_malformed_message_id_cannot_start_a_thread(self):
        for invalid in (b'<malformed>', b'<malformed,@example.org>', b'<a..b@example.org>'):
            self.mailbox.headers = b'From: sender@example.org\r\nMessage-ID: ' + invalid + b'\r\n\r\n'
            self.assertIn('error', await self.call('prepare_reply', **self.args))
