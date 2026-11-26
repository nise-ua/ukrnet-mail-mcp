import json
import unittest
import uuid
from unittest.mock import patch

from ukrnet_mail.server import server


class CursorTests(unittest.IsolatedAsyncioTestCase):
    async def test_cumulative_budget_and_one_use_cursor(self):
        account = uuid.uuid4().hex + '@ukr.net'
        class Mailbox:
            capabilities = (b'ESEARCH',)
            def __init__(self): self.calls = 0
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'1000']
            def response(self, name):
                if name == 'UIDNEXT': return name, [b'1001']
                if name == 'UIDVALIDITY': return name, [b'42']
                return name, [self.value]
            def uid(self, *args):
                self.calls += 1
                start = int(args[4].split(':')[0])
                self.value = b'UID MIN ' + str(start).encode()
                return 'OK', [None]
            def logout(self): pass
        boxes = []
        def connect():
            box = Mailbox()
            boxes.append(box)
            return box
        args = {'account': account, 'mailbox': 'INBOX', 'limit': 50}
        async def call(**changes):
            result = await server.call_tool('search_messages', {**args, **changes})
            return json.loads(result[0].text)
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=connect), patch('ukrnet_mail.server.acquire_search_session', return_value=0):
            first = await call()
            old = first['next_cursor']
            self.assertTrue(old)
            wrong = await call(continuation=old, mailbox='OTHER')
            self.assertIn('error', wrong)
            current = first
            for _ in range(9):
                current = await call(continuation=current['next_cursor'])
            self.assertTrue(current['incomplete'])
            self.assertIsNone(current['next_cursor'])
            self.assertEqual(current['resume_from_uid'], 101)
            self.assertEqual(len(boxes), 10)
            self.assertEqual(sum(box.calls for box in boxes), 100)
            replay = await call(continuation=old)
            self.assertIn('error', replay)
            self.assertEqual(len(boxes), 10)
