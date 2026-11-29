#!/usr/bin/env python3
"""Measure framework and local stdio overhead without mailbox access."""
import asyncio
import json
import statistics
import sys
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ukrnet_mail.server import server


ACCOUNT = 'benchmark@ukr.net'
SAMPLES = 7


async def _timed(call, name, arguments):
    started = time.perf_counter()
    result = await call(name, arguments)
    return (time.perf_counter() - started) * 1000, result


async def _sequence(call):
    create_ms, created = await _timed(call, 'create_draft', {
        'account': ACCOUNT,
        'fields': {'to': [ACCOUNT], 'subject': 'overhead check', 'body': 'local-only fixture'},
    })
    if isinstance(created, list):
        created = json.loads(created[0].text)
    elif created.structuredContent is not None:
        created = created.structuredContent
    else:
        created = json.loads(created.content[0].text)
    draft_id = created['id']
    samples = {'create_cold': [create_ms], 'inspect_warm': [], 'update_warm': []}
    for index in range(SAMPLES):
        elapsed, _ = await _timed(call, 'inspect_draft', {'account': ACCOUNT, 'draft_id': draft_id})
        samples['inspect_warm'].append(elapsed)
        elapsed, _ = await _timed(call, 'update_draft', {
            'account': ACCOUNT, 'draft_id': draft_id, 'fields': {'body': f'local-only fixture {index}'},
        })
        samples['update_warm'].append(elapsed)
    await call('delete_draft', {'account': ACCOUNT, 'draft_id': draft_id})
    return samples


def _summary(samples):
    return {name: {'samples': len(values), 'median_ms': round(statistics.median(values), 3),
                   'min_ms': round(min(values), 3), 'max_ms': round(max(values), 3)}
            for name, values in samples.items()}


async def main():
    in_process = await _sequence(server.call_tool)
    started = time.perf_counter()
    params = StdioServerParameters(command=sys.executable, args=['-m', 'ukrnet_mail.server'])
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        startup_ms = (time.perf_counter() - started) * 1000
        stdio = await _sequence(session.call_tool)
    print(json.dumps({'samples_per_warm_operation': SAMPLES,
                      'in_process_mcp': _summary(in_process),
                      'local_stdio': {'startup_ms': round(startup_ms, 3), **_summary(stdio)},
                      'connected_mcp': 'Measure separately in the host; transport and scheduling are host-controlled.'},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    asyncio.run(main())
