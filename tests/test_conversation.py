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

    async def test_discovery_reports_bounded_scope_and_ignores_same_subject_without_thread_evidence(self):
        seed = (b'1 (UID 10 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {100}',
                b'Message-ID: <seed@example.org>\r\nSubject: Re: Project\r\nDate: Sat, 1 Nov 2026 12:00:00 +0000\r\n\r\n')
        related = (b'2 (UID 11 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {100}',
                   b'Message-ID: <reply@example.org>\r\nReferences: <seed@example.org>\r\nSubject: Changed\r\n\r\n')
        unrelated = (b'3 (UID 12 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {100}',
                     b'Message-ID: <other@example.org>\r\nSubject: Project\r\n\r\n')
        class DiscoveryBox:
            def uid(self, command, *args):
                if command == 'FETCH' and args[0] == '10': return 'OK', [seed, b')']
                if command == 'SEARCH':
                    in_first_window = any(isinstance(x, str) and x.startswith('1:') for x in args)
                    return 'OK', [((b'11 12' if 'OR' in args else b'12') if in_first_window else b'')]
                if command == 'FETCH': return 'OK', [seed, b')', related, b')', unrelated, b')']
                raise AssertionError((command, args))
            def logout(self): pass
        server = FastMCP('discovery')
        register_conversation_tool(server, lambda a, m: (DiscoveryBox(), 42), lambda exc: {'error': 'redacted'})
        result = json.loads((await server.call_tool('discover_conversation', {'account': 'me@ukr.net',
            'reference_account': 'me@ukr.net', 'mailbox': 'INBOX', 'uid': 10, 'uidvalidity': 42, 'limit': 5}))[0].text)
        self.assertNotIn('error', result, result)
        self.assertEqual([x['uid'] for x in result['messages']], [10, 11])
        self.assertTrue(result['incomplete'])
        self.assertEqual(result['searched_scope']['uid_start'], 1)
        self.assertEqual(result['searched_scope']['threading_evidence_limit'], 10)

    async def test_discovery_rejects_oversized_search_response(self):
        seed = (b'1 (UID 10 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {40}',
                b'Message-ID: <seed@example.org>\r\n\r\n')
        class Oversized:
            def uid(self, command, *args):
                if command == 'FETCH': return 'OK', [seed, b')']
                return 'OK', [b' '.join(str(x).encode() for x in range(1, 502))]
            def logout(self): pass
        server = FastMCP('oversized discovery')
        register_conversation_tool(server, lambda a, m: (Oversized(), 42), lambda exc: {'error': 'redacted'})
        result = json.loads((await server.call_tool('discover_conversation', {'account': 'me@ukr.net',
            'reference_account': 'me@ukr.net', 'mailbox': 'INBOX', 'uid': 10, 'uidvalidity': 42}))[0].text)
        self.assertIn('safety limit', result['error'])

    async def test_discovery_reports_duplicate_ids_and_missing_candidates_without_following_cycles(self):
        seed = (b'1 (UID 10 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {40}',
                b'Message-ID: <seed@example.org>\r\n\r\n')
        duplicate_a = (b'2 (UID 11 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {80}',
                       b'Message-ID: <dup@example.org>\r\nReferences: <cycle@example.org>\r\n\r\n')
        duplicate_b = (b'3 (UID 12 BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES SUBJECT DATE)]<0> {80}',
                       b'Message-ID: <dup@example.org>\r\nReferences: <dup@example.org>\r\n\r\n')
        class Ambiguous:
            def uid(self, command, *args):
                if command == 'FETCH' and args[0] == '10': return 'OK', [seed, b')']
                if command == 'SEARCH': return 'OK', [b'11 12 13'] if any(str(x).startswith('1:') for x in args) else [b'']
                return 'OK', [seed, b')', duplicate_a, b')', duplicate_b, b')']
            def logout(self): pass
        server = FastMCP('ambiguous discovery')
        register_conversation_tool(server, lambda a, m: (Ambiguous(), 42), lambda exc: {'error': 'redacted'})
        result = json.loads((await server.call_tool('discover_conversation', {'account': 'me@ukr.net',
            'reference_account': 'me@ukr.net', 'mailbox': 'INBOX', 'uid': 10, 'uidvalidity': 42}))[0].text)
        self.assertEqual([x['uid'] for x in result['messages']], [10])
        self.assertIn('duplicate_message_ids', result['missing_evidence'])
        self.assertIn(13, result['missing_evidence'])
