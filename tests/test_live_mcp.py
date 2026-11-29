"""Opt-in end-to-end MCP checks; creates one self-addressed fixture message."""
import asyncio
import json
from pathlib import Path
from email.message import EmailMessage
from email.utils import make_msgid
import os
import re
import secrets
import smtplib
import ssl
import sys
import unittest

import certifi
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ukrnet_mail.credentials import get_password


@unittest.skipUnless(os.environ.get('UKRNET_LIVE_TEST') == '1', 'Set UKRNET_LIVE_TEST=1 to run the live MCP suite')
class LiveMcpTests(unittest.IsolatedAsyncioTestCase):
    async def test_self_addressed_message_and_mcp_workflows(self):
        account = os.environ.get('UKRNET_TEST_ACCOUNT', '').strip()
        self.assertRegex(account, r'^[a-z0-9][a-z0-9._+-]*@ukr\.net$')
        self.assertNotEqual(account, 'your-test-account@ukr.net')
        password = get_password(account)
        self.assertTrue(password, 'No Keychain application password for the test account')
        fixture_file = Path('.env.live-fixture')
        reuse = fixture_file.exists()
        if reuse:
            fixture = json.loads(fixture_file.read_text())
            self.assertEqual(fixture['account'], account, 'Fixture belongs to a different account')
            token = fixture['token']
        else:
            token = 'mcp-test-' + secrets.token_hex(12)
            fd = os.open(fixture_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as out:
                json.dump({'account': account, 'token': token}, out)
        subject = token + ' Привіт'
        body = 'Live MCP fixture: Привіт, Україно!'
        attachment = 'Test attachment: українська мова.'
        message = EmailMessage()
        message['From'] = account
        message['To'] = account
        message['Subject'] = subject
        message['Message-ID'] = make_msgid(domain='ukr.net')
        message.set_content(body)
        message.add_attachment(attachment, subtype='plain', filename='fixture.txt')
        context = ssl.create_default_context()
        paths = ssl.get_default_verify_paths()
        if (not paths.cafile and not paths.capath
                and paths.openssl_cafile_env not in os.environ
                and paths.openssl_capath_env not in os.environ
                and context.cert_store_stats()['x509_ca'] == 0):
            context.load_verify_locations(cafile=certifi.where())
        if not reuse:
            # Exactly one SMTP submission, always to the authenticated account. Never retry.
            try:
                with smtplib.SMTP_SSL('smtp.ukr.net', 465, context=context, timeout=30) as smtp:
                    smtp.login(account, password)
                    refused = smtp.send_message(message, from_addr=account, to_addrs=[account])
                self.assertFalse(refused, 'Provider refused the self-addressed fixture')
            except Exception:
                self.fail('Self-send failed or outcome is ambiguous; inspect the mailbox before rerunning')
            finally:
                password = None

        params = StdioServerParameters(command=sys.executable, args=['-m', 'ukrnet_mail.server', '--account', account])
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            names = {tool.name for tool in listed.tools}
            expected = {'list_folders', 'search_messages', 'search_mail', 'inspect_headers', 'read_message', 'check_recent_mail',
                        'retrieve_attachment', 'prepare_reply', 'inspect_conversation', 'create_draft',
                        'discover_conversation', 'set_message_state', 'move_messages', 'list_drafts', 'inspect_draft',
                        'update_draft', 'delete_draft', 'create_server_draft', 'list_server_drafts',
                        'inspect_server_draft', 'replace_server_draft', 'delete_server_draft', 'prepare_forward'}
            self.assertTrue(expected <= names, 'Expected MCP tools are missing')
            self.assertNotIn('send_draft', names, 'Default MCP launch must keep sending disabled')

            async def call(name, arguments):
                result = await session.call_tool(name, arguments)
                self.assertFalse(result.isError, f'{name} failed at MCP protocol level')
                value = result.structuredContent
                if value is None and len(result.content) == 1 and result.content[0].type == 'text':
                    value = json.loads(result.content[0].text)
                self.assertIsInstance(value, dict, f'{name} did not return structured data')
                self.assertNotIn('error', value, f'{name}: {value.get("error", "")}')
                return value

            folders = await call('list_folders', {})
            self.assertTrue(any('INBOX' in folder['identifier'].upper() for folder in folders['folders']))
            sent_folder = next(folder['identifier'] for folder in folders['folders'] if folder['role'] == 'sent')
            reference = None
            # Delivery can be asynchronous; only search is retried, never the send.
            for attempt in range(6):
                result = await call('search_messages', {'mailbox': 'INBOX', 'field': 'subject', 'query': token})
                if result['messages']:
                    reference = result['messages'][0]
                    break
                if attempt < 5:
                    await asyncio.sleep(5)
            self.assertIsNotNone(reference, 'Fixture not found; inspect mailbox before rerunning')
            typed = await call('search_mail', {'account': account, 'mailbox': 'INBOX', 'criteria': {'subject': token}})
            self.assertTrue(any(item['uid'] == reference['uid'] for item in typed['messages']))
            args = {'account': account, **reference}
            headers = await call('inspect_headers', args)
            self.assertIn(subject, headers['headers']['Subject'])
            read_result = await call('read_message', args)
            self.assertIn(body, read_result['content'])
            matches = [item for item in read_result['attachments'] if item['filename'] == 'fixture.txt']
            self.assertEqual(len(matches), 1)
            fetched = await call('retrieve_attachment', {**args, 'part': matches[0]['part']})
            self.assertIn(attachment, fetched['content'])
            conversation = await call('inspect_conversation', {'account': account, 'reference_account': account,
                'mailbox': 'INBOX', 'uidvalidity': reference['uidvalidity'], 'seed_uid': reference['uid'], 'candidate_uids': []})
            self.assertEqual([item['uid'] for item in conversation['messages']], [reference['uid']])
            discovered = await call('discover_conversation', {**args, 'limit': 5})
            self.assertTrue(discovered['incomplete'])
            self.assertIn('uid_start', discovered['searched_scope'])
            state = await call('set_message_state', {'account': account, 'mailbox': 'INBOX',
                'uidvalidity': reference['uidvalidity'], 'uids': [reference['uid']], 'read': True, 'starred': True})
            self.assertTrue(state['outcomes'][0]['ok'])
            recent = await call('check_recent_mail', {'mailbox': 'INBOX', 'days': 2, 'limit': 10})
            self.assertEqual(recent['mailbox'], 'INBOX')
            self.assertTrue(all(item['reference']['uid'] > 0 for item in recent['messages']))
            reply = await call('prepare_reply', {**args, 'body': 'Test reply draft'})
            self.assertEqual(reply['to'], [account])
            self.assertEqual(reply['subject'], 'Re: ' + subject)
            self.assertTrue(reply['in_reply_to'])
            await call('delete_draft', {'account': account, 'draft_id': reply['id']})
            draft = await call('create_draft', {'account': account, 'fields': {'to': [account], 'subject': token, 'body': body}})
            draft_args = {'account': account, 'draft_id': draft['id']}
            drafts = await call('list_drafts', {'account': account})
            self.assertTrue(any(item['id'] == draft['id'] for item in drafts['drafts']))
            self.assertEqual((await call('inspect_draft', draft_args))['body'], body)
            self.assertEqual((await call('update_draft', {**draft_args, 'fields': {'body': 'Updated'}}))['body'], 'Updated')
            self.assertTrue((await call('delete_draft', draft_args))['deleted'])
            synced = await call('create_server_draft', {'account': account, 'fields': {
                'to': [account], 'subject': token + ' synchronized Привіт', 'body': body}})
            synced_ref = synced['reference']
            synced_args = {'account': account, 'mailbox': synced_ref['mailbox'], 'uid': synced_ref['uid'],
                           'uidvalidity': synced_ref['uidvalidity']}
            self.assertIn(body, (await call('inspect_server_draft', synced_args))['body'])
            replaced = await call('replace_server_draft', {**synced_args,
                'fields': {'body': 'Updated across clients'}})
            self.assertFalse(replaced['atomic'])
            replacement = replaced['reference']
            self.assertTrue((await call('delete_server_draft', {'account': account, 'mailbox': replacement['mailbox'],
                'uid': replacement['uid'], 'uidvalidity': replacement['uidvalidity']}))['deleted'])
            movable = await call('create_server_draft', {'account': account, 'fields': {'subject': token + ' move fixture'}})
            moved = await call('move_messages', {'account': account, 'mailbox': movable['reference']['mailbox'],
                'uidvalidity': movable['reference']['uidvalidity'], 'uids': [movable['reference']['uid']], 'trash': True})
            self.assertTrue(moved['outcomes'][0]['ok'])
            deleted = await session.call_tool('inspect_draft', draft_args)
            self.assertIn('error', deleted.structuredContent or json.loads(deleted.content[0].text))
            stale = await session.call_tool('read_message', {**args, 'uidvalidity': reference['uidvalidity'] + 1})
            self.assertIn('stale', (stale.structuredContent or json.loads(stale.content[0].text)).get('error', '').lower())
            filed = await call('move_messages', {'account': account, 'mailbox': 'INBOX',
                'uidvalidity': reference['uidvalidity'], 'uids': [reference['uid']], 'destination': sent_folder})
            self.assertTrue(filed['outcomes'][0]['ok'])
            filed_ref = None
            for attempt in range(4):
                destination = await call('search_mail', {'account': account, 'mailbox': sent_folder,
                    'criteria': {'subject': token}, 'limit': 5})
                if destination['messages']:
                    filed_ref = destination['messages'][0]
                    break
                if attempt < 3: await asyncio.sleep(2)
            self.assertIsNotNone(filed_ref, 'Moved Inbox fixture did not become visible in the explicit folder')
            trashed = await call('move_messages', {'account': account, 'mailbox': sent_folder,
                'uidvalidity': filed_ref['uidvalidity'], 'uids': [filed_ref['uid']], 'trash': True})
            self.assertTrue(trashed['outcomes'][0]['ok'])
            fixture_file.unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
