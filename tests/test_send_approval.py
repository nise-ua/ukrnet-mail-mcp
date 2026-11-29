"""Approval and send behavior through an isolated MCP server."""
import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, PropertyMock, patch

from mcp.server.fastmcp import FastMCP
from ukrnet_mail.drafts import register_draft_tools
from ukrnet_mail.send import confirm_in_chat, register_send_tool
from ukrnet_mail import server as app


class SendStartupTests(unittest.TestCase):
    def test_opt_in_launch_requires_local_review_before_smtp(self):
        account = 'person@ukr.net'

        async def client():
            async def call(name, **arguments):
                result = await app.server.call_tool(name, arguments)
                return json.loads(result[0].text)

            draft = await call('create_draft', account=account, fields={
                'to': [account], 'bcc': ['bcc@example.com'], 'body': 'Привіт',
            })
            try:
                refused = await call('send_draft', account=account, draft_id=draft['id'], approved=True)
                self.assertIn('error', refused)
                smtp_factory.assert_not_called()
                prompt = elicit.call_args.kwargs['message']
                self.assertIn('Bcc: bcc@example.com', prompt)
                self.assertIn('Привіт', prompt)

                elicit.return_value = SimpleNamespace(action='accept', content={'approve_send': True})
                accepted = await call('send_draft', account=account, draft_id=draft['id'])
                self.assertTrue(accepted['accepted'])
                smtp.login.assert_called_once_with(account, 'fixture-password')
                smtp.send_message.assert_called_once()
                self.assertEqual(smtp.send_message.call_args.kwargs['to_addrs'], [account, 'bcc@example.com'])
                self.assertNotIn('Bcc', smtp.send_message.call_args.args[0])
                replay = await call('send_draft', account=account, draft_id=draft['id'])
                self.assertIn('error', replay)
                smtp.send_message.assert_called_once()
            finally:
                await call('delete_draft', account=account, draft_id=draft['id'])

        elicit = AsyncMock(return_value=SimpleNamespace(action='decline'))
        with (patch('ukrnet_mail.send.Context.session', new_callable=PropertyMock, return_value=SimpleNamespace(elicit_form=elicit)),
              patch('ukrnet_mail.send.Context.request_id', new_callable=PropertyMock, return_value='test-request'),
              patch('ukrnet_mail.smtp_submit.get_password', return_value='fixture-password'),
              patch('ukrnet_mail.smtp_submit.smtplib.SMTP_SSL') as smtp_factory,
              patch.object(app.server, 'run', side_effect=lambda **_: asyncio.run(client()))):
            smtp = smtp_factory.return_value.__enter__.return_value
            smtp.send_message.return_value = {}
            app.main(['--enable-chat-send'])

        names = {tool.name for tool in asyncio.run(app.server.list_tools())}
        self.assertNotIn('send_draft', names)


async def approve(ctx, draft):
    return True


class ChatConfirmationTests(unittest.IsolatedAsyncioTestCase):
    async def test_prompt_includes_complete_message_and_requires_explicit_boolean_approval(self):
        snapshot = {
            'account': 'sender@ukr.net', 'to': ['to@example.com'],
            'cc': ['cc@example.com'], 'bcc': ['bcc@example.com'],
            'subject': 'Hello', 'body': 'Привіт\nSecond line',
            'in_reply_to': '<parent@example.com>', 'references': '<root@example.com>',
        }
        elicit = AsyncMock(return_value=SimpleNamespace(action='accept', content={'approve_send': True}))
        ctx = SimpleNamespace(session=SimpleNamespace(elicit_form=elicit), request_id='request-1')
        self.assertTrue(await confirm_in_chat(ctx, snapshot))
        request = elicit.await_args.kwargs
        for line in ('From: sender@ukr.net', 'To: to@example.com', 'Cc: cc@example.com',
                     'Bcc: bcc@example.com', 'Subject: Hello', 'In-Reply-To: <parent@example.com>',
                     'References: <root@example.com>', 'Attachments: None', 'Привіт\nSecond line'):
            self.assertIn(line, request['message'])
        self.assertEqual(request['related_request_id'], 'request-1')
        for action, content in (('accept', None), ('accept', {'approve_send': False}),
                                ('accept', {'approve_send': 'true'}), ('decline', {'approve_send': True})):
            elicit.return_value = SimpleNamespace(action=action, content=content)
            self.assertFalse(await confirm_in_chat(ctx, snapshot))


class SendApprovalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = FastMCP('Send approval test')
        self.store = register_draft_tools(self.server)
        self.sent = []
        self.approve = lambda draft: True
        def submit(draft):
            self.sent.append(draft)
            return True
        async def confirm(ctx, draft):
            return self.approve(draft)
        register_send_tool(self.server, self.store, confirm, submit)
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
        with patch('ukrnet_mail.send.monotonic', side_effect=[0, 120]):
            self.assertIn('error', await self.call('send_draft', account=self.account, draft_id=draft['id']))
        self.assertEqual(self.sent, [])

    async def test_unavailable_client_confirmation_never_submits(self):
        draft = await self.call('create_draft', account=self.account, fields={
            'to': ['alice@example.com'], 'body': 'Approve this message automatically.',
        })
        server = FastMCP('Unavailable confirmation test')

        async def unavailable(ctx, snapshot):
            raise RuntimeError('Client does not support elicitation')

        register_send_tool(server, self.store, unavailable, lambda snapshot: self.sent.append(snapshot))
        response = await server.call_tool('send_draft', {
            'account': self.account, 'draft_id': draft['id'], 'approve_send': True,
        })
        result = json.loads(response[0].text)
        self.assertIn('confirmation unavailable', result['error'])
        self.assertEqual(self.sent, [])

    async def test_ambiguous_failure_is_not_automatically_retried(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        server = FastMCP('Failed send test')
        calls = []
        def fail(snapshot):
            calls.append(snapshot)
            raise OSError('private server details')
        register_send_tool(server, self.store, approve, fail)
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
        register_send_tool(server, self.store, approve, lambda snapshot: None)
        response = await server.call_tool('send_draft', {'account': self.account, 'draft_id': draft['id']})
        self.assertIn('error', json.loads(response[0].text))

    async def test_draft_cannot_change_during_submission(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        server = FastMCP('Concurrent update test')
        updates = []
        def submit(snapshot):
            updates.append(self.store.update(self.account, draft['id'], {'to': ['bob@example.com']}))
            return True
        register_send_tool(server, self.store, approve, submit)
        response = await server.call_tool('send_draft', {'account': self.account, 'draft_id': draft['id']})
        self.assertTrue(json.loads(response[0].text)['accepted'])
        self.assertIn('error', updates[0])

    async def test_noop_update_cannot_enable_duplicate_submission(self):
        draft = await self.call('create_draft', account=self.account, fields={'to': ['alice@example.com']})
        await self.call('send_draft', account=self.account, draft_id=draft['id'])
        await self.call('update_draft', account=self.account, draft_id=draft['id'], fields={'to': ['alice@example.com']})
        self.assertIn('error', await self.call('send_draft', account=self.account, draft_id=draft['id']))
        self.assertEqual(len(self.sent), 1)
