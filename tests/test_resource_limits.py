import asyncio
import json
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from ukrnet_mail.server import server


class ResourceLimitTests(unittest.TestCase):
    def test_search_rate_limit_blocks_even_new_cursors_before_connecting(self):
        account = uuid.uuid4().hex + '@ukr.net'
        class Mailbox:
            def login(self, *args): pass
            def select(self, *args, **kwargs): return 'OK', [b'0']
            def response(self, name): return name, [b'1']
            def logout(self): pass
        def call(start):
            result = asyncio.run(server.call_tool('search_messages', {'account': account, 'mailbox': 'INBOX', 'start_uid': start}))
            return json.loads(result[0].text)
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=Mailbox) as connect:
            for index in range(10):
                self.assertNotIn('error', call(index + 1))
            result = call(100000)
            self.assertIn('Wait', result['error'])
            self.assertGreater(result['retry_after_seconds'], 0)
            self.assertEqual(connect.call_count, 10)

    def test_search_rate_limit_is_atomic_across_concurrent_requests(self):
        from ukrnet_mail.limits import acquire_search_session
        account = uuid.uuid4().hex + '@ukr.net'
        with ThreadPoolExecutor(max_workers=20) as pool:
            results = list(pool.map(acquire_search_session, [account] * 20))
        self.assertEqual(results.count(0), 10)
        self.assertEqual(sum(value > 0 for value in results), 10)

    def test_concurrent_mail_operations_are_bounded_and_slots_released(self):
        entered = threading.Barrier(3)
        release = threading.Event()
        class Mailbox:
            def login(self, *args): pass
            def list(self):
                entered.wait(timeout=3)
                if not release.wait(3):
                    raise TimeoutError()
                return 'OK', [b'folder']
            def logout(self): pass
        def call():
            result = asyncio.run(server.call_tool('list_folders', {'account': 'test@ukr.net'}))
            return json.loads(result[0].text)
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=Mailbox) as connect:
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(call), pool.submit(call)]
                try:
                    entered.wait(timeout=3)
                    rejected = call()
                    self.assertIn('Too many', rejected['error'])
                    self.assertEqual(connect.call_count, 2)
                finally:
                    release.set()
                for future in futures:
                    self.assertIn('folders', future.result(timeout=3))
        # An exception from a protected operation must also release its slot.
        from ukrnet_mail.limits import bounded_mail_operation
        @bounded_mail_operation
        def fail(): raise RuntimeError('expected')
        for _ in range(3):
            with self.assertRaises(RuntimeError):
                fail()
