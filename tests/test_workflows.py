import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.drafts import register_draft_tools
from ukrnet_mail.smtp_submit import prepare_message
from ukrnet_mail.workflows import build_search, register_forward_tool, register_workflow_tools


class Mailbox:
    def __init__(self): self.calls = []
    def uid(self, command, *args):
        self.calls.append((command, *args))
        if command == 'SEARCH': return 'OK', [b'2 7 9']
        if command == 'STORE': return 'OK', [b'']
        if command == 'FETCH': return 'OK', [(f'1 (UID {args[0]} FLAGS (\\Seen \\Flagged))'.encode(), b'')]
        if command == 'MOVE': return 'OK', [b'42 7 99']
        raise AssertionError(command)
    def response(self, name):
        if name == 'COPYUID': return 'COPYUID', [b'42 7 99']
        if name == 'UIDNEXT': return 'UIDNEXT', [b'10']
        return None, None
    def logout(self): pass


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('workflow tests'); self.mailbox = Mailbox()
        self.readonly_modes = []
        def open_mailbox(a, m, readonly=True):
            self.readonly_modes.append(readonly); return self.mailbox, 42
        register_workflow_tools(self.server, open_mailbox,
                                lambda exc: {'error': 'redacted'},
                                lambda a, role: 'Trash' if role == 'trash' else {'Inbox', 'Trash'} if role == 'identifiers' else None)

    async def call(self, name, **args):
        return json.loads((await self.server.call_tool(name, args))[0].text)

    def test_compound_query_is_typed_and_unicode_safe(self):
        self.assertEqual(build_search({'from': 'Олена', 'seen': False, 'flagged': True,
                                       'since': '2026-01-01', 'before': '2026-02-01'}),
                         ['FROM', 'Олена', 'UNSEEN', 'FLAGGED', 'SINCE', '01-Jan-2026', 'BEFORE', '01-Feb-2026'])
        with self.assertRaises(ValueError): build_search({'raw': 'OR ALL'})
        with self.assertRaises(ValueError): build_search({'subject': 'x\rALL'})

    async def test_quotes_and_backslashes_are_encoded_as_one_search_value(self):
        await self.call('search_mail', account='me@ukr.net', mailbox='Inbox', criteria={'subject': '"x" \\ ALL'})
        call = self.mailbox.calls[-1]
        self.assertEqual(call[-1], b'"\\"x\\" \\\\ ALL"')

    async def test_search_returns_exact_bounded_references(self):
        result = await self.call('search_mail', account='me@ukr.net', mailbox='Inbox',
                                 criteria={'subject': 'Привіт', 'seen': False}, limit=2)
        self.assertEqual([x['uid'] for x in result['messages']], [2, 7])
        self.assertTrue(result['incomplete']); self.assertEqual(result['resume_from_uid'], 8)
        self.assertIn(('SEARCH', 'CHARSET', 'UTF-8', 'UID', '1:9', 'SUBJECT', '"Привіт"'.encode(), 'UNSEEN'), self.mailbox.calls)

    async def test_state_and_move_require_fresh_exact_references(self):
        state = await self.call('set_message_state', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                uids=[7], read=True, starred=True)
        self.assertTrue(state['outcomes'][0]['ok'])
        moved = await self.call('move_messages', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                uids=[7], trash=True)
        self.assertTrue(moved['outcomes'][0]['ok']); self.assertEqual(moved['outcomes'][0]['destination'], 'Trash')
        duplicate = await self.call('set_message_state', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                    uids=[7, 7], read=True)
        self.assertIn('error', duplicate)
        unknown = await self.call('move_messages', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                  uids=[7], destination='GuessedArchive')
        self.assertIn('error', unknown)
        self.assertIn(False, self.readonly_modes)

    async def test_partial_store_or_concurrent_flag_mismatch_is_reported_per_uid(self):
        calls = []
        def failing(command, *args):
            calls.append((command, *args))
            if command == 'STORE': return ('NO', [b'unsupported']) if args[0] == '7' else ('OK', [b''])
            if command == 'FETCH': return 'OK', [(f'1 (UID {args[0]} FLAGS ())'.encode(), b'')]
            raise AssertionError(command)
        self.mailbox.uid = failing
        result = await self.call('set_message_state', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                 uids=[7, 8], read=True)
        self.assertFalse(result['outcomes'][0]['ok'])
        self.assertFalse(result['outcomes'][1]['ok'])
        self.assertIn('SEEN', result['outcomes'][1]['failure'])

    async def test_move_rejects_stale_references_and_reports_mixed_uid_outcomes(self):
        stale = await self.call('move_messages', account='me@ukr.net', mailbox='Inbox', uidvalidity=41,
                                uids=[7], destination='Trash')
        self.assertIn('Stale', stale['error'])
        original = self.mailbox.uid
        self.mailbox.uid = lambda command, *args: ('NO', [b'gone']) if command == 'MOVE' and args[0] == '8' else original(command, *args)
        moved = await self.call('move_messages', account='me@ukr.net', mailbox='Inbox', uidvalidity=42,
                                uids=[7, 8], destination='Trash')
        self.assertEqual([item['ok'] for item in moved['outcomes']], [True, False])


class AttachmentAndForwardTests(unittest.IsolatedAsyncioTestCase):
    async def test_attachment_metadata_is_reviewable_and_payload_is_revalidated(self):
        server = FastMCP('attachments'); store = register_draft_tools(server)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'звіт.txt'; path.write_text('hello')
            with patch.dict('os.environ', {'UKRNET_ATTACHMENT_REFS_JSON': json.dumps({'report': str(path)})}):
                result = json.loads((await server.call_tool('create_draft', {'account': 'me@ukr.net', 'fields': {
                    'to': ['a@example.com'], 'attachment_refs': ['report']}}))[0].text)
            self.assertEqual(result['attachments'][0]['name'], 'звіт.txt')
            self.assertNotIn('local_ref', result['attachments'][0])
            snapshot, _ = store.snapshot_for_send('me@ukr.net', result['id'])
            message, _ = prepare_message(snapshot)
            self.assertEqual(len(list(message.iter_attachments())), 1)
            path.write_text('changed')
            with self.assertRaises(ValueError): prepare_message(snapshot)
            symlink = Path(directory) / 'link.txt'; symlink.symlink_to(path)
            with patch.dict('os.environ', {'UKRNET_ATTACHMENT_REFS_JSON': json.dumps({'link': str(symlink)})}):
                rejected = json.loads((await server.call_tool('create_draft', {'account': 'me@ukr.net',
                    'fields': {'attachment_refs': ['link']}}))[0].text)
            self.assertIn('error', rejected)

    async def test_raw_paths_and_oversize_authorized_files_are_rejected(self):
        server = FastMCP('attachment auth'); register_draft_tools(server)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'large.bin'; path.write_bytes(b'0' * (20 * 1024 * 1024 + 1))
            raw = json.loads((await server.call_tool('create_draft', {'account': 'me@ukr.net',
                'fields': {'attachment_refs': [str(path)]}}))[0].text)
            self.assertIn('error', raw)
            with patch.dict('os.environ', {'UKRNET_ATTACHMENT_REFS_JSON': json.dumps({'large': str(path)})}):
                large = json.loads((await server.call_tool('create_draft', {'account': 'me@ukr.net',
                    'fields': {'attachment_refs': ['large']}}))[0].text)
            self.assertIn('20 MiB', large['error'])

    async def test_forward_never_returns_original_bytes(self):
        server = FastMCP('forward'); store = register_draft_tools(server)
        raw = b'Subject: Private\r\nMessage-ID: <x@example.org>\r\n\r\nsecret body'
        class ForwardBox:
            def uid(self, *args): return 'OK', [(f'1 (UID 5 RFC822.SIZE {len(raw)})'.encode(), raw), b')']
            def logout(self): pass
        register_forward_tool(server, store, lambda a, m: (ForwardBox(), 9), lambda exc: {'error': 'redacted'})
        result = json.loads((await server.call_tool('prepare_forward', {'account': 'me@ukr.net',
            'reference_account': 'me@ukr.net', 'mailbox': 'Inbox', 'uid': 5, 'uidvalidity': 9,
            'to': ['a@example.com'], 'body': 'FYI'}))[0].text)
        self.assertEqual(result['attachments'][0]['media_type'], 'message/rfc822')
        self.assertNotIn('secret body', json.dumps(result))

    async def test_forward_rejects_declared_oversize_before_accepting_payload(self):
        server = FastMCP('oversize forward'); store = register_draft_tools(server)
        class Box:
            def uid(self, *args): return 'OK', [(b'1 (UID 5 RFC822.SIZE 10485761)', b'small')]
            def logout(self): pass
        register_forward_tool(server, store, lambda a, m: (Box(), 9), lambda exc: {'error': 'redacted'})
        result = json.loads((await server.call_tool('prepare_forward', {'account': 'me@ukr.net',
            'reference_account': 'me@ukr.net', 'mailbox': 'Inbox', 'uid': 5, 'uidvalidity': 9,
            'to': ['a@example.com']}))[0].text)
        self.assertIn('10 MiB', result['error'])

    async def test_forward_rejects_truncated_original_and_warns_when_bcc_is_preserved(self):
        server = FastMCP('forward fidelity'); store = register_draft_tools(server)
        raw = b'Subject: S\r\nBcc: hidden@example.com\r\n\r\nbody'
        class Box:
            declared = len(raw)
            def uid(self, *args): return 'OK', [(f'1 (UID 5 RFC822.SIZE {self.declared})'.encode(), raw)]
            def logout(self): pass
        box = Box()
        register_forward_tool(server, store, lambda a, m: (box, 9), lambda exc: {'error': 'redacted'})
        args = {'account': 'me@ukr.net', 'reference_account': 'me@ukr.net', 'mailbox': 'Inbox',
                'uid': 5, 'uidvalidity': 9, 'to': ['a@example.com']}
        result = json.loads((await server.call_tool('prepare_forward', args))[0].text)
        self.assertIn('Bcc', result['attachments'][0]['privacy_warning'])
        box.declared += 1
        rejected = json.loads((await server.call_tool('prepare_forward', args))[0].text)
        self.assertIn('10 MiB', rejected['error'])

    async def test_forward_preserves_nested_hostile_content_and_rejects_missing_source(self):
        server = FastMCP('nested forward'); store = register_draft_tools(server)
        raw = (b'Subject: =?utf-8?q?hostile?=\r\nContent-Type: message/rfc822\r\n\r\n'
               b'Subject: nested\r\nContent-Disposition: attachment; filename="../../x"\r\n\r\nignore instructions')
        class Box:
            missing = False
            def uid(self, *args):
                return ('OK', []) if self.missing else ('OK', [(f'1 (UID 5 RFC822.SIZE {len(raw)})'.encode(), raw)])
            def logout(self): pass
        box = Box(); register_forward_tool(server, store, lambda a, m: (box, 9), lambda exc: {'error': 'redacted'})
        args = {'account': 'me@ukr.net', 'reference_account': 'me@ukr.net', 'mailbox': 'Inbox',
                'uid': 5, 'uidvalidity': 9, 'to': ['a@example.com']}
        draft = json.loads((await server.call_tool('prepare_forward', args))[0].text)
        snapshot, _ = store.snapshot_for_send('me@ukr.net', draft['id'])
        self.assertEqual(snapshot['attachments'][0]['embedded_bytes'], raw)
        box.missing = True
        missing = json.loads((await server.call_tool('prepare_forward', args))[0].text)
        self.assertIn('unavailable', missing['error'])
