"""Offline safety tests for the optional live provider checker."""
import importlib.util
import io
import os
import ssl
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('provider_check', Path(__file__).parents[1] / 'scripts/provider_check.py')
provider = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provider)


class FakeIMAP:
    instances = []
    def __init__(self, *args, **kwargs):
        self.context = kwargs['ssl_context']
        self.instances.append(self)
    def login(self, *args): pass
    def logout(self): pass


class FakeSMTP:
    instances = []
    def __init__(self, *args, **kwargs):
        self.context = kwargs['context']
        self.sent = []
        self.instances.append(self)
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def login(self, *args): pass
    def send_message(self, message, **kwargs):
        self.sent.append((message, kwargs))
        return {}


class ProviderCheckTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.instances.clear()
        FakeIMAP.instances.clear()

    @patch.object(provider.smtplib, 'SMTP_SSL', FakeSMTP)
    @patch.object(provider.imaplib, 'IMAP4_SSL', FakeIMAP)
    def test_check_uses_trusted_roots_when_python_has_no_ca_store(self):
        paths = ssl.get_default_verify_paths()._replace(cafile=None, capath=None)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with patch.dict(os.environ, clear=True), patch('ssl.get_default_verify_paths', return_value=paths), patch('ssl.create_default_context', return_value=context):
            provider.run('person@ukr.net', 'secret')
        self.assertGreater(FakeIMAP.instances[0].context.cert_store_stats()['x509_ca'], 0)
        self.assertTrue(FakeSMTP.instances[0].context.check_hostname)
        self.assertEqual(FakeSMTP.instances[0].context.verify_mode, ssl.CERT_REQUIRED)

    @patch.object(provider.smtplib, 'SMTP_SSL', FakeSMTP)
    @patch.object(provider.imaplib, 'IMAP4_SSL', FakeIMAP)
    def test_default_is_authentication_only(self):
        provider.run('person@ukr.net', 'secret')
        self.assertEqual(FakeSMTP.instances[0].sent, [])
        self.assertTrue(FakeSMTP.instances[0].context.check_hostname)
        self.assertEqual(FakeSMTP.instances[0].context.verify_mode, provider.ssl.CERT_REQUIRED)
        self.assertTrue(FakeIMAP.instances[0].context.check_hostname)
        self.assertEqual(FakeIMAP.instances[0].context.verify_mode, provider.ssl.CERT_REQUIRED)

    @patch.object(provider.smtplib, 'SMTP_SSL', FakeSMTP)
    @patch.object(provider.imaplib, 'IMAP4_SSL', FakeIMAP)
    def test_confirmation_requires_exact_account_and_self_send_only(self):
        with self.assertRaises(ValueError): provider.run('person@ukr.net', 'secret', True, 'someone@ukr.net')
        self.assertEqual(FakeSMTP.instances[0].sent, [])
        provider.run('person@ukr.net', 'secret', True, 'person@ukr.net')
        smtp = FakeSMTP.instances[-1]
        self.assertEqual(len(smtp.sent), 1)
        message, options = smtp.sent[0]
        self.assertEqual(options['to_addrs'], ['person@ukr.net'])
        self.assertEqual(options['from_addr'], 'person@ukr.net')
        self.assertIn('Привіт', message.get_content())

    @patch.object(provider.smtplib, 'SMTP_SSL', FakeSMTP)
    @patch.object(provider.imaplib, 'IMAP4_SSL', FakeIMAP)
    def test_rejects_injection_before_network(self):
        with self.assertRaises(ValueError): provider.run('person@ukr.net\r\nCc:evil@example.com', 'secret', True, 'person@ukr.net')
        self.assertEqual(FakeSMTP.instances, [])

    def test_main_redacts_provider_exceptions(self):
        stderr = io.StringIO()
        with patch.object(provider.sys, 'argv', ['provider_check.py']), patch.object(provider.sys.stdin, 'isatty', return_value=True), patch('builtins.input', return_value='person@ukr.net'), patch.object(provider, 'get_password', return_value='secret'), patch.object(provider, 'run', side_effect=RuntimeError('secret private message content')), patch.object(provider.sys, 'stderr', stderr):
            self.assertEqual(provider.main(), 1)
        self.assertNotIn('secret', stderr.getvalue())
        self.assertNotIn('private message content', stderr.getvalue())

    def test_main_uses_test_account_environment_variable(self):
        with patch.dict(os.environ, {'UKRNET_TEST_ACCOUNT': 'person@ukr.net'}), patch.object(provider.sys, 'argv', ['provider_check.py']), patch.object(provider.sys.stdin, 'isatty', return_value=True), patch('builtins.input') as prompt, patch.object(provider, 'get_password', return_value='secret') as password, patch.object(provider, 'run') as run:
            self.assertEqual(provider.main(), 0)
        prompt.assert_not_called()
        password.assert_called_once_with('person@ukr.net')
        run.assert_called_once_with('person@ukr.net', 'secret', False, None)
