import os
import json
import ssl
import unittest
from unittest.mock import patch

from ukrnet_mail.server import connect_imap, main, server


class ImapTlsTests(unittest.TestCase):
    def test_connect_loads_trusted_roots_when_python_has_no_ca_paths(self):
        paths = ssl.get_default_verify_paths()._replace(cafile=None, capath=None)
        empty_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with (
            patch.dict(os.environ, clear=True),
            patch('ssl.get_default_verify_paths', return_value=paths),
            patch('ssl.create_default_context', return_value=empty_context),
            patch('ukrnet_mail.server.BoundedIMAP4SSL') as imap,
        ):
            connect_imap()

        context = imap.call_args.kwargs['ssl_context']
        self.assertGreater(context.cert_store_stats()['x509_ca'], 0)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)


class FolderToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_launch_account_is_used_when_tool_omits_account(self):
        with (
            patch.object(server, 'run') as run,
            patch('ukrnet_mail.server.get_password', return_value=None) as password,
        ):
            main(['--account', 'person@ukr.net'])
            try:
                result = await server.call_tool('list_folders', {})
                self.assertIn('local setup', str(result))
                password.assert_called_once_with('person@ukr.net')
                run.assert_called_once_with(transport='stdio')
            finally:
                main([])

    async def test_lists_folders_using_saved_credentials(self):
        class Mailbox:
            def login(self, account, password):
                self.login_args = (account, password)
            def list(self):
                return 'OK', [b'(\\HasNoChildren) "/" "INBOX"']
            def logout(self):
                pass
        mailbox = Mailbox()
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('INBOX', str(result))
        self.assertEqual(mailbox.login_args, ('person@ukr.net', 'secret'))

    async def test_authentication_error_does_not_leak_secret(self):
        import imaplib
        class Mailbox:
            def login(self, account, password):
                raise imaplib.IMAP4.error('secret')
            def logout(self):
                pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('login', str(result))
        self.assertNotIn('secret', str(result))
        payload = json.loads(result[0].text)
        self.assertEqual(payload['diagnostic_code'], 'imap_login_failed')
        self.assertEqual(payload['failed_stage'], 'login')
        self.assertIn('login', payload['stage_timings_ms'])

    async def test_folder_command_failure_is_distinct_from_login(self):
        import imaplib
        class Mailbox:
            def login(self, *args): pass
            def list(self): raise imaplib.IMAP4.error('secret folder detail')
            def logout(self): pass
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        payload = json.loads(result[0].text)
        self.assertEqual(payload['diagnostic_code'], 'imap_list_failed')
        self.assertEqual(payload['failed_stage'], 'list')
        self.assertNotIn('secret', str(result))

    async def test_credential_store_failure_is_actionable_and_redacted(self):
        with patch('ukrnet_mail.server.get_password', side_effect=RuntimeError('secret')):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('Credential store unavailable', str(result))
        self.assertNotIn('secret', str(result))

    async def test_network_error_does_not_leak_credentials(self):
        with patch('ukrnet_mail.server.get_password', return_value='secret'), patch('ukrnet_mail.server.connect_imap', side_effect=OSError('secret')):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('Secure IMAP connection failed', str(result))
        self.assertNotIn('secret', str(result))
        self.assertEqual(json.loads(result[0].text)['diagnostic_code'], 'imap_connect_failed')

    async def test_missing_credentials_never_connects(self):
        with patch('ukrnet_mail.server.get_password', return_value=None), patch('ukrnet_mail.server.connect_imap') as connect:
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('local setup', str(result))
        connect.assert_not_called()
