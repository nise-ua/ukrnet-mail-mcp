"""SMTP submission for drafts approved through the send coordinator."""
import os
import re
import smtplib
import ssl
from email.message import EmailMessage

import certifi

from .credentials import get_password
from .thread_ids import MESSAGE_ID
from .workflows import read_attachment

# Intentionally accept only simple ASCII mailboxes, not display names or SMTPUTF8.
_ADDRESS = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\Z", re.ASCII)
_ACCOUNT = re.compile(r'[a-z0-9][a-z0-9._+-]*@ukr\.net\Z', re.ASCII)


def prepare_message(snapshot):
    """Validate and serialize exactly the approved draft; never add Bcc headers."""
    account = snapshot['account']
    if not isinstance(account, str) or not _ACCOUNT.fullmatch(account):
        raise ValueError('Invalid sender account.')
    recipients = []
    for field in ('to', 'cc', 'bcc'):
        values = snapshot[field]
        if not isinstance(values, list):
            raise ValueError('Invalid recipient list.')
        for address in values:
            if (not isinstance(address, str) or len(address) > 254
                    or not _ADDRESS.fullmatch(address) or '..' in address):
                raise ValueError('Use simple ASCII email addresses for recipients.')
            recipients.append(address)
    if not recipients:
        raise ValueError('Add at least one recipient.')
    message = EmailMessage()
    message['From'] = account
    for field in ('to', 'cc'):
        if snapshot[field]:
            message[field.title()] = ', '.join(snapshot[field])
    message['Subject'] = snapshot['subject']
    for key, header in (('in_reply_to', 'In-Reply-To'), ('references', 'References')):
        value = snapshot[key]
        if value:
            ids = MESSAGE_ID.findall(value)
            if ' '.join(ids) != value or (key == 'in_reply_to' and len(ids) != 1):
                raise ValueError('Invalid threading headers.')
            message[header] = value
    message.set_content(snapshot['body'])
    for attachment in snapshot['attachments']:
        data = read_attachment(attachment)
        main, sub = attachment['media_type'].split('/', 1)
        message.add_attachment(data, maintype=main, subtype=sub, filename=attachment['name'])
    return message, recipients


def submit_smtp(snapshot):
    """Submit once over verified TLS; a truthy result means every recipient was accepted.

    Caller must independently enforce trusted exact-payload approval and handle
    exceptions as potentially ambiguous. Never retry or append to Sent here.
    """
    message, recipients = prepare_message(snapshot)
    account = snapshot['account']
    password = get_password(account)
    if not password:
        raise ValueError('Account has no saved application password.')
    context = ssl.create_default_context()
    paths = ssl.get_default_verify_paths()
    if (not paths.cafile and not paths.capath
            and paths.openssl_cafile_env not in os.environ
            and paths.openssl_capath_env not in os.environ
            and context.cert_store_stats()['x509_ca'] == 0):
        context.load_verify_locations(cafile=certifi.where())
    with smtplib.SMTP_SSL('smtp.ukr.net', 465, context=context, timeout=30) as smtp:
        smtp.login(account, password)
        return not smtp.send_message(message, from_addr=account, to_addrs=recipients)
