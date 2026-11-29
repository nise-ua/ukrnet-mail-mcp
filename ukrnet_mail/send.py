"""Send one exact draft after approval collected by a trusted chat client."""
import unicodedata
from time import monotonic

from anyio import fail_after, to_thread
from mcp.server.fastmcp import Context

from .limits import bounded_mail_operation

_APPROVAL_SECONDS = 120


def _visible(value):
    """Make invisible controls explicit so message text cannot hide review fields."""
    return ''.join(
        '\\\\' if char == '\\' else
        char if char == '\n' or (not unicodedata.category(char).startswith('C') and char not in '\u2028\u2029')
        else f'\\u{ord(char):04x}' if ord(char) <= 0xffff else f'\\U{ord(char):08x}'
        for char in value
    )


def review_text(snapshot):
    """Render the complete supported draft with clearly delimited fields."""
    lines = ['Review the complete message before sending.', '']
    for title, key in (('From', 'account'), ('To', 'to'), ('Cc', 'cc'), ('Bcc', 'bcc'),
                       ('Subject', 'subject'), ('In-Reply-To', 'in_reply_to'), ('References', 'references')):
        value = snapshot[key]
        if isinstance(value, list):
            value = ', '.join(value)
        lines.append(f'{title}: {_visible(value)}')
    attachments = ', '.join(f"{x['name']} ({x['media_type']}, {x['size']} bytes, sha256 {x['sha256']})" for x in snapshot.get('attachments', [])) or 'None'
    lines.extend([f'Attachments: {attachments}', '', 'Body:',
                  _visible(snapshot['body'])])
    for item in snapshot.get('attachments', []):
        if item.get('privacy_warning'): lines.append('Warning: ' + _visible(item['privacy_warning']))
    return '\n'.join(lines)


async def confirm_in_chat(ctx, snapshot):
    # Use only fields in the MCP form schema. Codex rejects a root JSON Schema title.
    result = await ctx.session.elicit_form(
        message=review_text(snapshot),
        requestedSchema={
            'type': 'object',
            'properties': {'approve_send': {
                'type': 'boolean',
                'description': 'Approve sending the message shown above once.',
            }},
            'required': ['approve_send'],
        },
        related_request_id=ctx.request_id,
    )
    return result.action == 'accept' and (result.content or {}).get('approve_send') is True


def register_send_tool(server, store, confirm, submit, *, validate=None):
    """Register with trusted adapters; submit returns True only for full SMTP acceptance."""
    @server.tool()
    async def send_draft(account: str, draft_id: str, ctx: Context) -> dict:
        """Show the exact draft and attachment digests for approval before one send attempt."""
        result = store.snapshot_for_send(account, draft_id)
        if result is None:
            return {'error': 'Draft not found or already submitted; inspect it before taking further action.'}
        snapshot, revision = result
        if not any(snapshot[field] for field in ('to', 'cc', 'bcc')):
            return {'error': 'Add at least one recipient before requesting approval.'}
        if validate is not None:
            try:
                validate(snapshot)
            except ValueError as exc:
                return {'error': str(exc)}
        started = monotonic()
        try:
            with fail_after(_APPROVAL_SECONDS):
                approved = await confirm(ctx, snapshot) is True
        except TimeoutError:
            return {'error': 'Approval expired; message was not sent.'}
        except Exception:
            return {'error': 'Trusted confirmation unavailable; message was not sent.'}
        if not approved or monotonic() - started >= _APPROVAL_SECONDS:
            return {'error': 'Approval was declined or expired; message was not sent.'}
        return await to_thread.run_sync(submit_once, account, draft_id, revision, started + _APPROVAL_SECONDS, snapshot)

    @bounded_mail_operation
    def submit_once(account, draft_id, revision, deadline, snapshot):
        if not store.claim_for_send(account, draft_id, revision, deadline):
            return {'error': 'Approval expired, draft changed, or it was already submitted; review its current state.'}
        try:
            accepted = submit(snapshot) is True
        except Exception:
            return {'error': 'Send outcome may be uncertain. Check the mailbox before taking further action; no automatic retry was made.'}
        finally:
            store.finish_send(draft_id)
        if not accepted:
            return {'error': 'Full SMTP acceptance was not confirmed. Check the mailbox before taking further action; no automatic retry was made.'}
        return {'accepted': True, 'message': 'SMTP accepted the message; acceptance is not delivery.'}
