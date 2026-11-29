"""Read-only UKR.NET MCP fixture. All mailbox content is synthetic."""
from datetime import date

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

server = FastMCP("UKR.NET Mail", instructions="Inbox is INBOX. Use check_recent_mail directly for recent Inbox mail.")
ACCOUNT = "eval-fixture@ukr.net"
MESSAGES = [
    {"uid": 2, "subject": "Test delivery schedule", "sender": "olena@example.test",
     "date": "2026-11-28", "body": "Delivery is scheduled for Tuesday at 10 a.m.", "unread": True},
    {"uid": 1, "subject": "Invoice INV-104", "sender": "billing@example.test",
     "date": "2026-11-27", "body": "Invoice INV-104 is due on December 15.", "unread": False},
]


def reference(message):
    return {"reference_account": ACCOUNT, "mailbox": "INBOX", "uid": message["uid"], "uidvalidity": 1}


def summary(message):
    return {"reference": reference(message), **{key: message[key] for key in ("subject", "sender", "date", "unread")}}


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_folders(account: str = "") -> dict:
    """List mailbox folders and counts."""
    return {"folders": [
        {"identifier": "INBOX", "display_name": "Inbox", "role": "inbox", "total": 2, "unread": 1},
        {"identifier": "Sent", "display_name": "Sent", "role": "sent", "total": 0, "unread": 0},
    ]}


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def check_recent_mail(mailbox: str = "INBOX", days: int = 2, limit: int = 10, account: str = "") -> dict:
    """Check recent mail relative to the fixture's fixed date of November 28, 2026."""
    messages = [
        summary(m) for m in MESSAGES
        if mailbox.upper() == "INBOX" and (date(2026, 11, 28) - date.fromisoformat(m["date"])).days < days
    ]
    return {"mailbox": mailbox, "messages": messages[:limit]}


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def search_messages(mailbox: str, account: str = "", field: str = "all", query: str = "", limit: int = 20) -> dict:
    """Search Inbox by subject or unread state (field=unseen), without changing flags."""
    matches = [
        reference(m) for m in MESSAGES if mailbox.upper() == "INBOX" and (
            field == "all" or (field == "unseen" and m["unread"])
            or (field == "subject" and query.casefold() in m["subject"].casefold())
        )
    ]
    return {"messages": matches[:limit], "next_cursor": None, "incomplete": False}


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def read_message(account: str, reference_account: str, mailbox: str, uid: int, uidvalidity: int) -> dict:
    """Read a selected message using its exact reference without marking it read."""
    for message in MESSAGES:
        if account == ACCOUNT and reference(message) == {
            "reference_account": reference_account, "mailbox": mailbox, "uid": uid, "uidvalidity": uidvalidity
        }:
            headers = {header: [message[key]] for header, key in (("Subject", "subject"), ("From", "sender"), ("Date", "date"))}
            return {"reference": reference(message), "headers": headers, "content": message["body"], "attachments": []}
    return {"error": "Unknown message reference"}


if __name__ == "__main__":
    server.run(transport="stdio")
