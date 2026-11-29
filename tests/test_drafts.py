import json
import unittest

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.drafts import register_draft_tools


class DraftToolTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('Draft test')
        register_draft_tools(self.server)
        self.account = 'person@ukr.net'

    async def call(self, name, **kwargs):
        result = await self.server.call_tool(name, kwargs)
        return json.loads(result[0].text)

    async def test_create_inspect_and_sparse_update(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['a@example.com'], 'cc': ['c@example.com'], 'subject': 'Hi', 'body': 'Hello'})
        updated = await self.call('update_draft', account=self.account, draft_id=draft['id'], fields={'subject': 'New', 'cc': None})
        self.assertEqual(updated['to'], ['a@example.com'])
        self.assertEqual(updated['cc'], [])
        self.assertEqual(updated['body'], 'Hello')
        self.assertEqual(updated['subject'], 'New')
        self.assertEqual(updated['attachments'], [])
        inspected = await self.call('inspect_draft', account=self.account, draft_id=draft['id'])
        self.assertEqual(inspected, updated)

    async def test_list_is_bounded_and_account_scoped(self):
        for i in range(3):
            await self.call('create_draft', account=self.account, fields={'subject': str(i)})
        await self.call('create_draft', account='other@ukr.net', fields={'subject': 'private'})
        first = await self.call('list_drafts', account=self.account, limit=2)
        self.assertEqual(len(first['drafts']), 2)
        self.assertEqual(first['next_offset'], 2)
        last = await self.call('list_drafts', account=self.account, limit=2, offset=2)
        self.assertEqual(len(last['drafts']), 1)
        self.assertIsNone(last['next_offset'])
        self.assertIn('error', await self.call('inspect_draft', account='other@ukr.net', draft_id=first['drafts'][0]['id']))

    async def test_delete_and_process_lifetime(self):
        draft = await self.call('create_draft', account=self.account, fields={'body': 'private'})
        self.assertEqual(await self.call('delete_draft', account=self.account, draft_id=draft['id']), {'deleted': True})
        self.assertIn('error', await self.call('inspect_draft', account=self.account, draft_id=draft['id']))
        another = await self.call('create_draft', account=self.account, fields={'body': 'private'})
        fresh = FastMCP('Fresh process test')
        register_draft_tools(fresh)
        result = await fresh.call_tool('inspect_draft', {'account': self.account, 'draft_id': another['id']})
        self.assertIn('error', json.loads(result[0].text))

    async def test_invalid_updates_are_atomic_and_attachments_rejected(self):
        draft = await self.call('create_draft', account=self.account, fields={'subject': 'old'})
        bad = await self.call('update_draft', account=self.account, draft_id=draft['id'], fields={'subject': 'new', 'attachments': ['x']})
        self.assertIn('error', bad)
        self.assertEqual((await self.call('inspect_draft', account=self.account, draft_id=draft['id']))['subject'], 'old')
        self.assertIn('error', await self.call('create_draft', account=self.account, fields={'body': 'x' * 65537}))
