#!/usr/bin/env python3
"""Opt-in live UKR.NET checks. Never run as part of the automated test suite."""
import argparse
from email.message import EmailMessage
from email.utils import make_msgid
import imaplib
import os
import re
import smtplib
import ssl
import sys

import certifi

from ukrnet_mail.credentials import get_password


ACCOUNT = re.compile(r'^[a-z0-9][a-z0-9._+-]*@ukr\.net$')


def _message_count(imap, mailbox, message_id):
    status, _ = imap.select(mailbox, readonly=True)
    if status != 'OK':
        raise RuntimeError(f'Could not open {mailbox}')
    if '"' in message_id or '\\' in message_id:
        raise ValueError('Unsafe Message-ID returned by the local message generator')
    status, data = imap.uid('SEARCH', None, 'HEADER', 'Message-ID', f'"{message_id}"')
    if status != 'OK' or not data:
        raise RuntimeError(f'Could not search {mailbox}')
    return len(data[0].split())


def run(account, password, send_self=False, confirm=None, *, verify_sent=False, sent_mailbox=None):
    """Check verified TLS/authentication; optionally send exactly one message to self."""
    if not ACCOUNT.fullmatch(account):
        raise ValueError('Enter the dedicated lowercase UKR.NET account address.')
    if not password:
        raise ValueError('No application password found in the local Keychain.')
    context = ssl.create_default_context()
    paths = ssl.get_default_verify_paths()
    if (not paths.cafile and not paths.capath
        and paths.openssl_cafile_env not in os.environ
        and paths.openssl_capath_env not in os.environ
        and context.cert_store_stats()['x509_ca'] == 0):
        context.load_verify_locations(cafile=certifi.where())
    imap = imaplib.IMAP4_SSL('imap.ukr.net', 993, ssl_context=context, timeout=30)
    try:
        imap.login(account, password)
        print('IMAP TLS and authentication: passed')
    finally:
        try: imap.logout()
        except Exception: pass
    with smtplib.SMTP_SSL('smtp.ukr.net', 465, context=context, timeout=30) as smtp:
        smtp.login(account, password)
        print('SMTP TLS and authentication: passed')
        if not send_self:
            print('Self-send: skipped; enable explicitly to test Unicode and sent-folder behavior.')
            return
        if confirm != account:
            raise ValueError('Self-send cancelled: confirmation did not exactly match the account.')
        message = EmailMessage()
        message['From'] = account
        message['To'] = account
        message['Subject'] = 'UKR.NET integration test — Привіт'
        message['Message-ID'] = make_msgid(domain='ukr.net')
        message.set_content('Dedicated account self-test: Привіт, Україно!')
        # One SMTP submission, with no retries and no append to Sent.
        refused = smtp.send_message(message, from_addr=account, to_addrs=[account])
        if refused:
            print('SMTP reported recipient refusal; do not automatically retry.')
        else:
            print('SMTP accepted one self-addressed message; acceptance is not delivery.')
        if not verify_sent:
            print('Verification: skipped; use --verify-sent with the provider Sent mailbox name.')
            return None
    if not sent_mailbox:
        raise ValueError('Sent mailbox name is required for verification.')
    verifier = imaplib.IMAP4_SSL('imap.ukr.net', 993, ssl_context=context, timeout=30)
    try:
        verifier.login(account, password)
        inbox_matches = _message_count(verifier, 'INBOX', message['Message-ID'])
        sent_matches = _message_count(verifier, sent_mailbox, message['Message-ID'])
    finally:
        try: verifier.logout()
        except Exception: pass
    if inbox_matches != 1:
        raise RuntimeError(f'Inbox contains {inbox_matches} matching messages; expected exactly one')
    if sent_matches > 1:
        raise RuntimeError(f'Sent mailbox contains {sent_matches} matching messages; expected at most one')
    print(f'Inbox contains one matching message; Sent contains {sent_matches}; no IMAP append was performed.')
    return {'inbox_matches': inbox_matches, 'sent_matches': sent_matches}


def main():
    parser = argparse.ArgumentParser(description='Opt-in provider check for a dedicated UKR.NET account.')
    parser.add_argument('--send-self', action='store_true', help='allow one explicitly confirmed message addressed only to the same account')
    parser.add_argument('--verify-sent', action='store_true', help='after self-send, count matching copies in Inbox and Sent and reject duplicates')
    parser.add_argument('--sent-mailbox', help='exact provider mailbox name used for sent messages')
    args = parser.parse_args()
    if args.verify_sent and (not args.send_self or not args.sent_mailbox):
        parser.error('--verify-sent requires --send-self and --sent-mailbox')
    if not sys.stdin.isatty():
        print('Run this check interactively in a local terminal.', file=sys.stderr)
        return 2
    account = os.environ.get('UKRNET_TEST_ACCOUNT', '').strip()
    if not account:
        account = input('Dedicated lowercase UKR.NET address: ').strip()
    if not ACCOUNT.fullmatch(account):
        print('Invalid dedicated account address.', file=sys.stderr)
        return 2
    confirm = None
    if args.send_self:
        print('This will submit one test email to this same account. No retry or Sent-folder append will occur.')
        confirm = input('Type the same account address to confirm: ').strip()
        if confirm != account:
            print('Self-send cancelled.', file=sys.stderr)
            return 2
    try:
        run(
            account, get_password(account), args.send_self, confirm,
            verify_sent=args.verify_sent, sent_mailbox=args.sent_mailbox,
        )
    except Exception:
        # Provider exception strings can include credentials or mailbox contents.
        print('Provider check failed or outcome was ambiguous. Check access, network, certificates and application password; do not automatically retry a send.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
