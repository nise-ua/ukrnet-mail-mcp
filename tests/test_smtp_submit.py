import unittest
from unittest.mock import patch

from ukrnet_mail.smtp_submit import prepare_message, submit_smtp


def draft():
    return {'account': 'test@ukr.net', 'to': ['a@example.com'], 'cc': ['c@example.com'],
            'bcc': ['b@example.com'], 'subject': 'Привіт', 'body': 'Текст',
            'attachments': [], 'in_reply_to': '<one@example.com>',
            'references': '<one@example.com>'}


class SMTPTests(unittest.TestCase):
    def test_submission_authenticates_as_sender_and_hides_bcc(self):
        with patch('ukrnet_mail.smtp_submit.get_password', return_value='secret') as credentials, \
             patch('ukrnet_mail.smtp_submit.smtplib.SMTP_SSL') as factory:
            smtp = factory.return_value.__enter__.return_value
            smtp.send_message.return_value = {}
            self.assertTrue(submit_smtp(draft()))
        credentials.assert_called_once_with('test@ukr.net')
        smtp.login.assert_called_once_with('test@ukr.net', 'secret')
        args, kwargs = smtp.send_message.call_args
        self.assertNotIn('Bcc', args[0])
        self.assertEqual(str(args[0]['Subject']), 'Привіт')
        self.assertEqual(kwargs, {'from_addr': 'test@ukr.net', 'to_addrs': ['a@example.com', 'c@example.com', 'b@example.com']})
        self.assertTrue(factory.call_args.kwargs['context'].check_hostname)
        self.assertEqual(factory.call_args.kwargs['context'].verify_mode, 2)

    def test_refused_recipient_is_not_full_acceptance(self):
        with patch('ukrnet_mail.smtp_submit.get_password', return_value='secret'), \
             patch('ukrnet_mail.smtp_submit.smtplib.SMTP_SSL') as factory:
            smtp = factory.return_value.__enter__.return_value
            smtp.send_message.return_value = {'b@example.com': (550, b'refused')}
            self.assertFalse(submit_smtp(draft()))
            smtp.send_message.assert_called_once()

    def test_rejects_invalid_addresses_attachments_and_thread_headers(self):
        for field, value in [('to', ['Name <a@example.com>']), ('bcc', ['x@example.com\nBcc: y@example.com']),
                             ('attachments', ['file']), ('references', '<id@example.com> injected')]:
            with self.subTest(field=field):
                snapshot = draft()
                snapshot[field] = value
                with self.assertRaises(ValueError):
                    prepare_message(snapshot)
