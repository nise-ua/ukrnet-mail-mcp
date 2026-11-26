import unittest
from unittest.mock import patch
from ukrnet_mail import setup


class SetupTests(unittest.TestCase):
    def test_setup_stores_masked_password(self):
        with patch('ukrnet_mail.setup.input', return_value='person@ukr.net'), patch('ukrnet_mail.setup.getpass.getpass', return_value='secret'), patch('ukrnet_mail.setup.save_password') as save:
            self.assertEqual(setup.main(['connect']), 0)
        save.assert_called_once_with('person@ukr.net', 'secret')

    def test_storage_failure_does_not_print_secret(self):
        with patch('ukrnet_mail.setup.input', return_value='person@ukr.net'), patch('ukrnet_mail.setup.getpass.getpass', return_value='secret'), patch('ukrnet_mail.setup.save_password', side_effect=RuntimeError('secret')), patch('builtins.print') as output:
            self.assertEqual(setup.main(['connect']), 1)
        self.assertNotIn('secret', str(output.call_args_list))

    def test_disconnect_removes_credentials(self):
        with patch('ukrnet_mail.setup.input', return_value='person@ukr.net'), patch('ukrnet_mail.setup.delete_password') as delete:
            self.assertEqual(setup.main(['disconnect']), 0)
        delete.assert_called_once_with('person@ukr.net')
