"""IMAP transport limits for one bounded network operation."""
import imaplib
import time

MAX_LITERAL_BYTES = 131072
MAX_LINE_BYTES = 131072
MAX_CONNECTION_BYTES = 2 * 1024 * 1024
OPERATION_SECONDS = 60


class BoundedIMAP4SSL(imaplib.IMAP4_SSL):
    """Bound inbound literals and total connection lifetime, including greeting."""

    def __init__(self, *args, **kwargs):
        self._deadline = time.monotonic() + OPERATION_SECONDS
        self._read_buffer = bytearray()
        self._received_bytes = 0
        super().__init__(*args, **kwargs)

    def _read_chunk(self):
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('IMAP operation timed out')
        self.sock.settimeout(min(remaining, 30))
        chunk = self.file.read1(16384)
        if not chunk:
            raise self.abort('IMAP connection closed')
        self._received_bytes += len(chunk)
        if self._received_bytes > MAX_CONNECTION_BYTES:
            raise self.abort('IMAP operation exceeded the incoming data limit')
        self._read_buffer.extend(chunk)

    def read(self, size):
        if size < 0 or size > MAX_LITERAL_BYTES:
            raise self.abort('IMAP response literal exceeded the size limit')
        while len(self._read_buffer) < size:
            self._read_chunk()
        result = bytes(self._read_buffer[:size])
        del self._read_buffer[:size]
        return result

    def readline(self):
        while True:
            newline = self._read_buffer.find(b'\n')
            if newline >= 0:
                if newline + 1 > MAX_LINE_BYTES:
                    raise self.abort('IMAP response line exceeded the size limit')
                result = bytes(self._read_buffer[:newline + 1])
                del self._read_buffer[:newline + 1]
                return result
            if len(self._read_buffer) > MAX_LINE_BYTES:
                raise self.abort('IMAP response line exceeded the size limit')
            self._read_chunk()

    def send(self, data):
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('IMAP operation timed out')
        self.sock.settimeout(min(remaining, 30))
        return super().send(data)

    def logout(self):
        try:
            return super().logout()
        finally:
            try:
                self.shutdown()
            except OSError:
                pass
