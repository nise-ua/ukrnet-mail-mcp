"""Approval and send behavior through an isolated MCP server."""
import json
import unittest
from unittest.mock import patch

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.drafts import register_draft_tools
from ukrnet_mail.send import register_send_tool


class SendApprovalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('Send approval test')
        self.store = register_draft_tools(self.server)
        self.sent = []
        self.approve = lambda draft: True
        def submit(draft):
            self.sent.append(draft)
            return True
        register_send_tool(self.server, self.store, lambda draft: self.approve(draft), submit)
        self.account = 'person@ukr.net'

    async def call(self, name, **kwargs):
        result = await self.server.call_tool(name, kwargs)
        return json.loads(result[0].text)

    async def test_approval_sends_exact_snapshot_only_once(self):
        draft = await self.call('create_draft', account=self.account, fields={
            'to': ['alice@example.com'], 'cc': ['c@example.com'],
            'bcc': ['b@example.com'], 'subject': 'Hello', 'body': 'Привіт',
        })
        result = await self.call('send_draft', account=self.account, draft_id=draft['id'])
        self.assertTrue(result['accepted'])
        self.assertEqual(self.sent, [draft])
        again = await self.call('send_draft', account=self.account, draft_id=draft['id'])
        self.assertIn('error', again)
        self.assertEqual(len(self.sent), 1)

    async def test_changed_draft_cannot_reuse_approval(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com'], 'body': 'old'})
        def edit_during_confirmation(snapshot):
            self.store.update(self.account, draft['id'], {'to': ['bob@example.com']})
            return True
        self.approve = edit_during_confirmation
        result = await self.call('send_draft', account=self.account, draft_id=draft['id'])
        self.assertIn('error', result)
        self.assertEqual(self.sent, [])

    async def test_declined_or_expired_approval_never_submits(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        self.approve = lambda snapshot: False
        self.assertIn('error', await self.call('send_draft', account=self.account, draft_id=draft['id']))
        self.approve = lambda snapshot: True
        with patch('ukrnet_mail.send.time.monotonic', side_effect=[0, 120]):
            self.assertIn('error', await self.call('send_draft', account=self.account, draft_id=draft['id']))
        self.assertEqual(self.sent, [])

    async def test_ambiguous_failure_is_not_automatically_retried(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        server = FastMCP('Failed send test')
        calls = []
        def fail(snapshot):
            calls.append(snapshot)
            raise OSError('private server details')
        register_send_tool(server, self.store, lambda snapshot: True, fail)
        async def send():
            response = await server.call_tool('send_draft', {'account': self.account, 'draft_id': draft['id']})
            return json.loads(response[0].text)
        first = await send()
        self.assertIn('uncertain', first['error'])
        self.assertNotIn('private', first['error'])
        self.assertIn('error', await send())
        self.assertEqual(len(calls), 1)

    async def test_adapter_must_explicitly_confirm_acceptance(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        server = FastMCP('Unconfirmed submission test')
        register_send_tool(server, self.store, lambda snapshot: True, lambda snapshot: None)
        response = await server.call_tool('send_draft', {'account': self.account, 'draft_id': draft['id']})
        self.assertIn('error', json.loads(response[0].text))

    async def test_draft_cannot_change_during_submission(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        server = FastMCP('Concurrent update test')
        updates = []
        def submit(snapshot):
            updates.append(self.store.update(self.account, draft['id'], {'to': ['bob@example.com']}))
            return True
        register_send_tool(server, self.store, lambda snapshot: True, submit)
        response = await server.call_tool('send_draft', {'account': self.account, 'draft_id': draft['id']})
        self.assertTrue(json.loads(response[0].text)['accepted'])
        self.assertIn('error', updates[0])

    async def test_noop_update_cannot_enable_duplicate_submission(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        await self.call('send_draft', account=self.account, draft_id=draft['id'])
        await self.call('update_draft', account=self.account, draft_id=draft['id'], fields={'to': ['alice@example.com']})
        self.assertIn('error', await self.call('send_draft', account=self.account, draft_id=draft['id']))
        self.assertEqual(len(self.sent), 1)
