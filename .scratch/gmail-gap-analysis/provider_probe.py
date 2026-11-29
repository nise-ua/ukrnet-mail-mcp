#!/usr/bin/env python3
"""Read-only UKR.NET IMAP capability probe; never prints credentials or account data."""

import imaplib
import re
import ssl
import subprocess
import sys
from email.message import EmailMessage
from email.utils import make_msgid

import certifi

from ukrnet_mail.credentials import get_password


def keychain_account():
    result = subprocess.run(
        ["security", "find-generic-password", "-s", "ukrnet-mail"],
        check=True,
        capture_output=True,
        text=True,
    )
    match = re.search(r'"acct"<blob>="([^"]+)"', result.stdout + result.stderr)
    if not match:
        raise RuntimeError("No UKR.NET Keychain account metadata found")
    return match.group(1)


def main():
    account = keychain_account()
    password = get_password(account)
    context = ssl.create_default_context(cafile=certifi.where())
    client = imaplib.IMAP4_SSL("imap.ukr.net", 993, ssl_context=context, timeout=30)
    try:
        client.login(account, password)
        if "--cleanup-fixture" in sys.argv:
            for mailbox in ("Drafts", "Trash"):
                status, _ = client.select(mailbox, readonly=False)
                if status != "OK":
                    raise RuntimeError(f"{mailbox} SELECT failed during cleanup")
                status, found = client.uid("SEARCH", None, "SUBJECT", '"UKR.NET capability probe draft"')
                uids = found[0].split() if status == "OK" and found else []
                if len(uids) > 1:
                    raise RuntimeError(f"Refusing ambiguous cleanup in {mailbox}")
                if uids:
                    status, _ = client.uid("STORE", uids[0], "+FLAGS.SILENT", "(\\Deleted)")
                    if status != "OK":
                        raise RuntimeError(f"Cleanup mark failed in {mailbox}")
                    status, _ = client.uid("EXPUNGE", uids[0])
                    if status != "OK":
                        raise RuntimeError(f"UID EXPUNGE cleanup failed in {mailbox}")
                    print(f"FIXTURE_CLEANUP_{mailbox.upper()}=passed")
                else:
                    print(f"FIXTURE_CLEANUP_{mailbox.upper()}=not_found")
            return
        status, capability = client.capability()
        if status != "OK":
            raise RuntimeError("CAPABILITY failed")
        tokens = sorted({token.decode("ascii", "replace") for row in capability for token in row.split()})
        print("CAPABILITIES=" + " ".join(tokens))
        status, folders = client.list()
        if status != "OK":
            raise RuntimeError("LIST failed")
        print("FOLDERS=" + " | ".join(row.decode("ascii", "replace") for row in folders))
        for mailbox in ("Inbox", "Drafts", "Sent", "Trash"):
            status, values = client.status(mailbox, "(MESSAGES UNSEEN UIDNEXT UIDVALIDITY)")
            safe = values[0].decode("ascii", "replace") if status == "OK" and values else "unavailable"
            print(f"STATUS_{mailbox.upper()}={status} {safe}")
        status, _ = client.select("Inbox", readonly=True)
        if status != "OK":
            raise RuntimeError("read-only SELECT failed")
        flags = client.response("FLAGS")
        permanent = client.response("PERMANENTFLAGS")
        print("FLAGS=" + repr(flags))
        print("PERMANENTFLAGS=" + repr(permanent))
        if "--write-fixture" in sys.argv:
            message_id = make_msgid(domain="ukr.net")
            fixture = EmailMessage()
            fixture["From"] = account
            fixture["To"] = account
            fixture["Subject"] = "UKR.NET capability probe draft"
            fixture["Message-ID"] = message_id
            fixture.set_content("Synthetic draft created only to validate IMAP capabilities.")
            status, response = client.append("Drafts", "(\\Draft)", None, fixture.as_bytes())
            if status != "OK":
                raise RuntimeError("Draft APPEND failed")
            print("DRAFT_APPEND=passed")
            status, _ = client.select("Drafts", readonly=False)
            if status != "OK":
                raise RuntimeError("Drafts SELECT failed")
            status, found = client.uid("SEARCH", None, "HEADER", "Message-ID", f'"{message_id}"')
            draft_uids = found[0].split() if status == "OK" and found else []
            if len(draft_uids) != 1:
                raise RuntimeError("Could not resolve unique appended draft")
            draft_uid = draft_uids[0]
            status, _ = client.uid("STORE", draft_uid, "+FLAGS.SILENT", "(\\Seen \\Flagged)")
            if status != "OK":
                raise RuntimeError("Flag STORE failed")
            status, fetched = client.uid("FETCH", draft_uid, "(UID FLAGS)")
            if status != "OK" or not fetched or b"\\Seen" not in fetched[0] or b"\\Flagged" not in fetched[0]:
                raise RuntimeError("Stored flags were not observable")
            print("FLAG_STORE=passed")
            status, _ = client.uid("MOVE", draft_uid, "Trash")
            if status != "OK":
                raise RuntimeError("UID MOVE failed")
            status, remaining = client.uid("SEARCH", None, "HEADER", "Message-ID", f'"{message_id}"')
            if status != "OK" or (remaining and remaining[0].split()):
                raise RuntimeError("Moved fixture remained in Drafts")
            print("UID_MOVE=passed")
            status, _ = client.select("Trash", readonly=False)
            if status != "OK":
                raise RuntimeError("Trash SELECT failed")
            status, found = client.uid("SEARCH", None, "HEADER", "Message-ID", f'"{message_id}"')
            trash_uids = found[0].split() if status == "OK" and found else []
            if len(trash_uids) != 1:
                raise RuntimeError("Moved fixture not found uniquely in Trash")
            status, _ = client.uid("STORE", trash_uids[0], "+FLAGS.SILENT", "(\\Deleted)")
            if status != "OK":
                raise RuntimeError("Fixture delete mark failed")
            status, _ = client.uid("EXPUNGE", trash_uids[0])
            if status != "OK":
                raise RuntimeError("UID EXPUNGE cleanup failed")
            print("FIXTURE_CLEANUP=passed")
    finally:
        password = None
        try:
            client.logout()
        except Exception:
            pass


if __name__ == "__main__":
    main()
