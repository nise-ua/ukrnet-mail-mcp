import os
import unittest
from unittest.mock import patch

from ukrnet_mail.server import main, server


class ConfiguredCredentialTests(unittest.IsolatedAsyncioTestCase):
    async def test_environment_account_is_the_default_for_folder_listing(self):
        class Mailbox:
            def login(self, account, password):
                self.credentials = (account, password)
            def list(self):
                return 'OK', [b'INBOX']
            def logout(self):
                pass
        mailbox = Mailbox()
        env = {'UKRNET_CREDENTIAL_SOURCE': 'environment', 'UKRNET_ACCOUNT': 'person@ukr.net', 'UKRNET_APP_PASSWORD': 'secret'}
        with patch.dict(os.environ, env, clear=True), patch.object(server, 'run'), patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            try:
                main([])
                result = await server.call_tool('list_folders', {})
                self.assertIn('INBOX', str(result))
                self.assertEqual(mailbox.credentials, ('person@ukr.net', 'secret'))
            finally:
                with patch.dict(os.environ, {}, clear=True):
                    main([])

    async def test_environment_credentials_are_used_only_for_the_configured_account(self):
        class Mailbox:
            def login(self, account, password):
                self.credentials = (account, password)
            def list(self):
                return 'OK', [b'INBOX']
            def logout(self):
                pass
        mailbox = Mailbox()
        env = {'UKRNET_CREDENTIAL_SOURCE': 'environment', 'UKRNET_ACCOUNT': 'person@ukr.net', 'UKRNET_APP_PASSWORD': 'secret'}
        with patch.dict(os.environ, env, clear=True), patch('ukrnet_mail.credentials.backend') as backend, patch('ukrnet_mail.server.connect_imap', return_value=mailbox) as connect:
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
            mismatch = await server.call_tool('list_folders', {'account': 'other@ukr.net'})
        self.assertIn('INBOX', str(result))
        self.assertEqual(mailbox.credentials, ('person@ukr.net', 'secret'))
        self.assertIn('account', str(mismatch).lower())
        self.assertNotIn('secret', str(mismatch))
        self.assertEqual(connect.call_count, 1)
        backend.assert_not_called()

    async def test_keychain_is_default_and_does_not_fall_back_on_failure(self):
        env = {'UKRNET_ACCOUNT': 'person@ukr.net', 'UKRNET_APP_PASSWORD': 'secret'}
        with patch.dict(os.environ, env, clear=True), patch('ukrnet_mail.credentials.backend', side_effect=RuntimeError('secret')), patch('ukrnet_mail.server.connect_imap') as connect:
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('Credential store unavailable', str(result))
        self.assertNotIn('secret', str(result))
        connect.assert_not_called()

    async def test_explicit_keychain_wins_over_environment_credentials(self):
        class Mailbox:
            def login(self, account, password):
                self.credentials = (account, password)
            def list(self):
                return 'OK', [b'INBOX']
            def logout(self):
                pass
        mailbox = Mailbox()
        env = {'UKRNET_CREDENTIAL_SOURCE': 'keychain', 'UKRNET_ACCOUNT': 'person@ukr.net', 'UKRNET_APP_PASSWORD': 'environment-secret'}
        with patch.dict(os.environ, env, clear=True), patch('ukrnet_mail.credentials.backend') as backend, patch('ukrnet_mail.server.connect_imap', return_value=mailbox):
            backend.return_value.get_password.return_value = 'keychain-secret'
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('INBOX', str(result))
        self.assertEqual(mailbox.credentials, ('person@ukr.net', 'keychain-secret'))
        backend.return_value.get_password.assert_called_once_with('ukrnet-mail', 'person@ukr.net')

    async def test_environment_password_is_redacted_from_authentication_errors(self):
        import imaplib
        class Mailbox:
            def login(self, account, password):
                raise imaplib.IMAP4.error(password)
            def logout(self):
                pass
        env = {'UKRNET_CREDENTIAL_SOURCE': 'environment', 'UKRNET_ACCOUNT': 'person@ukr.net', 'UKRNET_APP_PASSWORD': 'secret'}
        with patch.dict(os.environ, env, clear=True), patch('ukrnet_mail.server.connect_imap', return_value=Mailbox()):
            result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
        self.assertIn('authentication', str(result))
        self.assertNotIn('secret', str(result))

    async def test_missing_or_invalid_selected_configuration_fails_closed(self):
        for env in ({'UKRNET_CREDENTIAL_SOURCE': 'environment', 'UKRNET_ACCOUNT': 'person@ukr.net'},
                    {'UKRNET_CREDENTIAL_SOURCE': 'environment', 'UKRNET_APP_PASSWORD': 'secret'},
                    {'UKRNET_CREDENTIAL_SOURCE': 'unknown', 'UKRNET_APP_PASSWORD': 'secret'}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True), patch('ukrnet_mail.credentials.backend') as backend, patch('ukrnet_mail.server.connect_imap') as connect:
                result = await server.call_tool('list_folders', {'account': 'person@ukr.net'})
                self.assertIn('error', str(result).lower())
                self.assertNotIn('secret', str(result))
                backend.assert_not_called()
                connect.assert_not_called()
