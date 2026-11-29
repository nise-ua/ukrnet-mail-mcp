import socket
import threading
import unittest
from unittest.mock import patch

from ukrnet_mail.bounded_imap import BoundedIMAP4SSL, MAX_LITERAL_BYTES, MAX_LINE_BYTES, MAX_CONNECTION_BYTES


class Socket:
    def __init__(self, data=b''):
        self.data = data
        self.read_count = 0

    def settimeout(self, timeout): self.timeout = timeout

    def recv(self, size):
        self.read_count += 1
        chunk, self.data = self.data[:size], self.data[size:]
        return chunk


def transport(data):
    client = BoundedIMAP4SSL.__new__(BoundedIMAP4SSL)
    client._deadline = 100
    client._read_buffer = bytearray()
    client._received_bytes = 0
    client.sock = Socket(data)
    return client


class BoundedIMAPTests(unittest.TestCase):
    @patch('ukrnet_mail.bounded_imap.time.monotonic', return_value=1)
    def test_readline_preserves_following_literal_and_line(self, clock):
        client = transport(b'* FETCH {3}\r\nabc)\r\n')
        self.assertEqual(client.readline(), b'* FETCH {3}\r\n')
        self.assertEqual(client.read(3), b'abc')
        self.assertEqual(client.readline(), b')\r\n')

    @patch('ukrnet_mail.bounded_imap.time.monotonic', return_value=1)
    def test_rejects_oversize_literal_before_reading(self, clock):
        client = transport(b'secret')
        with self.assertRaises(client.abort):
            client.read(MAX_LITERAL_BYTES + 1)
        self.assertEqual(client.sock.read_count, 0)

    @patch('ukrnet_mail.bounded_imap.time.monotonic', return_value=1)
    def test_rejects_oversize_line(self, clock):
        client = transport(b'a' * (MAX_LINE_BYTES + 1) + b'\r\n')
        with self.assertRaises(client.abort):
            client.readline()

    @patch('ukrnet_mail.bounded_imap.time.monotonic', return_value=100)
    def test_expired_operation_refuses_network_read(self, clock):
        client = transport(b'not read')
        with self.assertRaises(TimeoutError):
            client.readline()
        self.assertEqual(client.sock.read_count, 0)

    @patch('ukrnet_mail.bounded_imap.time.monotonic', return_value=1)
    def test_aggregate_bytes_are_bounded_across_reads(self, clock):
        client = transport(b'abc\r\n')
        client._received_bytes = MAX_CONNECTION_BYTES - 1
        with self.assertRaises(client.abort):
            client.readline()

    def test_logout_closes_socket_even_when_command_fails(self):
        client = transport(b'')
        client._deadline = 0
        client.state = 'SELECTED'
        client.tagged_commands = {}
        client.tagnum = 0
        client.tagpre = b'Z'
        client.debug = 0
        with patch.object(client, 'shutdown') as shutdown:
            with self.assertRaises(Exception):
                client.logout()
        shutdown.assert_called()

    def test_imap_wire_rejects_oversize_literal_before_server_sends_body(self):
        client_socket, server_socket = socket.socketpair()
        failures = []
        def serve():
            try:
                with server_socket, server_socket.makefile('rb') as stream:
                    server_socket.sendall(b'* OK ready\r\n')
                    while True:
                        line = stream.readline()
                        if not line:
                            return
                        tag, command = line.split(b' ', 1)
                        if command.upper().startswith(b'CAPABILITY'):
                            server_socket.sendall(b'* CAPABILITY IMAP4REV1\r\n' + tag + b' OK done\r\n')
                        elif command.upper().startswith(b'LOGIN'):
                            server_socket.sendall(tag + b' OK done\r\n')
                        elif command.upper().startswith(b'EXAMINE'):
                            server_socket.sendall(b'* 1 EXISTS\r\n' + tag + b' OK done\r\n')
                        elif command.upper().startswith(b'UID FETCH'):
                            server_socket.sendall(b'* 1 FETCH (UID 1 BODY[1] {9999999}\r\n')
                            return
                        else:
                            raise AssertionError(line)
            except Exception as exc:
                failures.append(exc)
        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        class Client(BoundedIMAP4SSL):
            def _create_socket(self, timeout): return client_socket
        client = Client('localhost')
        try:
            client.login('user', 'pass')
            client.select('INBOX', readonly=True)
            with self.assertRaises(client.abort):
                client.uid('FETCH', '1', '(BODY.PEEK[1])')
        finally:
            client.shutdown()
            thread.join(timeout=3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(failures, [])
