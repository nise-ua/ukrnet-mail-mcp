import unittest
from unittest.mock import patch

from ukrnet_mail.server import server


class FolderToolTests(unittest.IsolatedAsyncioTestCase):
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
        self.assertIn('authentication', str(result))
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

    async def test_missing_credentials_never_connects(self):
        with patch('ukrnet_mail.server.get_password', return_value=None), patch('ukrnet_mail.server.connect_imap') as connect:
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('local setup', str(result))
        connect.assert_not_called()
