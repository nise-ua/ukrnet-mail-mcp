"""Local synthetic ESEARCH check; makes no network connections."""
import platform
import resource
import sys
import time
import tracemalloc
from bisect import bisect_left

from ukrnet_mail.search import search_page


class SparseMailbox:
    capabilities = (b'ESEARCH',)
    def __init__(self, messages):
        self.messages = messages
        self.commands = 0
    def uid(self, *args):
        self.commands += 1
        start = int(args[4].split(':')[0])
        index = bisect_left(self.messages, start)
        self.result = b'UID MIN ' + str(self.messages[index]).encode() if index < len(self.messages) else b'UID'
        return 'OK', [None]
    def response(self, name):
        return name, [self.result]


if __name__ == '__main__':
    tracemalloc.start()
    started = time.perf_counter()
    mailbox = SparseMailbox(list(range(1_000, 100_001_000, 1_000)))
    values, cursor, incomplete = search_page(mailbox, 'ALL', '', 99_999_001, 100_000_000, 50)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = peak_rss if sys.platform == 'darwin' else peak_rss * 1024
    print(f'Platform: {platform.platform()} / {platform.machine()}, Python {sys.version.split()[0]}')
    print(f'Fixture: {len(mailbox.messages):,} UIDs; found {len(values)}; commands {mailbox.commands}; cursor {cursor}; incomplete {incomplete}')
    print(f'Elapsed: {elapsed:.6f} s; peak traced Python allocations: {peak / (1024 * 1024):.2f} MiB')
    print(f'Peak process RSS: {peak_rss_bytes / (1024 * 1024):.2f} MiB')
