import json
import unittest
from mcp.server.fastmcp import FastMCP
from ukrnet_mail.server_drafts import register_server_draft_tools


class DraftMailbox:
    def __init__(self): self.calls = []; self.appended = []
    def append(self, mailbox, flags, when, payload):
        self.appended.append(payload); return 'OK', [b'APPEND completed']
    def response(self, name): return ('APPENDUID', [b'42 9']) if name == 'APPENDUID' else (None, None)
    def uid(self, command, *args):
        self.calls.append((command, *args))
        if command == 'SEARCH': return 'OK', [b'3 9']
        if command == 'FETCH': return 'OK', [(b'1 (UID 3 FLAGS (\\Draft) BODY[]<0> {42}', b'To: old@example.com\r\nSubject: old\r\n\r\nbody'), b')']
        if command in ('STORE', 'EXPUNGE'): return 'OK', [b'']
        return 'NO', []
    def logout(self): pass


class ServerDraftTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('server drafts'); self.box = DraftMailbox()
        register_server_draft_tools(self.server, lambda a, m, readonly=True: (self.box, 42),
                                    lambda exc: {'error': 'redacted'}, lambda a, role: 'Drafts' if role == 'drafts' else None)

    async def call(self, name, **kwargs):
        return json.loads((await self.server.call_tool(name, kwargs))[0].text)

    async def test_create_and_list_return_stable_server_references(self):
        created = await self.call('create_server_draft', account='me@ukr.net', fields={
            'to': ['a@example.com'], 'subject': 'Привіт', 'body': 'text'})
        self.assertEqual(created['storage'], 'server-backed')
        self.assertEqual(created['reference']['uid'], 9)
        self.assertIn(b'Content-Type: text/plain', self.box.appended[0])
        listed = await self.call('list_server_drafts', account='me@ukr.net')
        self.assertEqual([x['uid'] for x in listed['drafts']], [3, 9])

    async def test_create_resolves_unique_message_id_when_provider_omits_appenduid(self):
        self.box.response = lambda name: ('APPENDUID', [None])
        original_uid = self.box.uid
        self.box.uid = lambda command, *args: ('OK', [b'12']) if command == 'SEARCH' else original_uid(command, *args)
        created = await self.call('create_server_draft', account='me@ukr.net', fields={'subject': 'fallback'})
        self.assertEqual(created['reference']['uid'], 12)
        self.assertFalse(created['reference']['uidplus_mapping'])

    async def test_replace_appends_before_exact_uid_expunge_and_reports_non_atomicity(self):
        result = await self.call('replace_server_draft', account='me@ukr.net', mailbox='Drafts', uid=3,
                                 uidvalidity=42, fields={'subject': 'new'})
        self.assertFalse(result['atomic']); self.assertTrue(result['old_removed'])
        self.assertEqual(self.box.calls[-2:], [('STORE', '3', '+FLAGS.SILENT', '(\\Deleted)'), ('EXPUNGE', '3')])

    async def test_stale_delete_does_not_mutate(self):
        old = self.server
        server = FastMCP('stale')
        register_server_draft_tools(server, lambda a, m, readonly=True: (self.box, 43),
                                    lambda exc: {'error': 'redacted'}, lambda a, role: 'Drafts')
        result = json.loads((await server.call_tool('delete_server_draft', {'account': 'me@ukr.net',
            'mailbox': 'Drafts', 'uid': 3, 'uidvalidity': 42}))[0].text)
        self.assertIn('Stale', result['error'])

    async def test_delete_refuses_uid_without_draft_flag(self):
        class NonDraft(DraftMailbox):
            def uid(self, command, *args):
                if command == 'FETCH': return 'OK', [(b'1 (UID 3 FLAGS (\\Seen))', b'')]
                return super().uid(command, *args)
        box = NonDraft(); server = FastMCP('non-draft')
        register_server_draft_tools(server, lambda a, m, readonly=True: (box, 42),
                                    lambda exc: {'error': 'redacted'}, lambda a, role: 'Drafts')
        result = json.loads((await server.call_tool('delete_server_draft', {'account': 'me@ukr.net',
            'mailbox': 'Drafts', 'uid': 3, 'uidvalidity': 42}))[0].text)
        self.assertIn('not an existing draft', result['error'])
        self.assertFalse(any(call[0] == 'STORE' for call in box.calls))
