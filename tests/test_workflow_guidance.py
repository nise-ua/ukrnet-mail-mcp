import unittest

from ukrnet_mail.server import server


class WorkflowGuidanceTests(unittest.TestCase):
    def test_server_guides_direct_recent_mail_and_bounded_selected_reads(self):
        instructions = server.instructions
        self.assertIn('check_recent_mail on Inbox directly', instructions)
        self.assertIn('list folders only', instructions)
        self.assertIn('at most two messages concurrently', instructions)
        self.assertIn('sender, subject, date, and relevant body text', instructions)
        self.assertIn('retain full details only when needed', instructions)
        self.assertIn('not call descending UID chronological order', instructions)


if __name__ == '__main__':
    unittest.main()
