"""Length-prefixed TCP stream messages (Python 3.10+).

Run tests: python framed_stream.py
Use send_frame(sock, b'hello') and recv_frame(sock) on connected sockets.
A four-byte unsigned network-order length precedes each payload.
EOF between frames returns None; EOF inside a frame raises EOFError.
Set socket timeouts in callers. This protocol does not provide encryption.
"""
import socket
import struct
import unittest

MAX_FRAME = 1024 * 1024


def _read_exact(sock, size, allow_eof=False):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            if allow_eof and not data:
                return None
            raise EOFError("truncated frame")
        data.extend(chunk)
    return bytes(data)


def send_frame(sock, payload):
    if len(payload) > MAX_FRAME:
        raise ValueError("frame too large")
    sock.sendall(struct.pack("!I", len(payload)) + payload)


def recv_frame(sock):
    header = _read_exact(sock, 4, allow_eof=True)
    if header is None:
        return None
    size = struct.unpack("!I", header)[0]
    if size > MAX_FRAME:
        raise ValueError("frame too large; close connection")
    return _read_exact(sock, size)


class FrameTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = socket.socketpair()
        for sock in (self.a, self.b):
            sock.settimeout(1)
            self.addCleanup(sock.close)

    def test_multiple_frames(self):
        send_frame(self.a, b"abc")
        send_frame(self.a, b"")
        self.assertEqual(recv_frame(self.b), b"abc")
        self.assertEqual(recv_frame(self.b), b"")

    def test_clean_eof(self):
        self.a.shutdown(socket.SHUT_WR)
        self.assertIsNone(recv_frame(self.b))

    def test_truncated_payload(self):
        self.a.sendall(struct.pack("!I", 3) + b"x")
        self.a.shutdown(socket.SHUT_WR)
        with self.assertRaises(EOFError):
            recv_frame(self.b)

    def test_truncated_header(self):
        self.a.sendall(b"\x00")
        self.a.shutdown(socket.SHUT_WR)
        with self.assertRaises(EOFError):
            recv_frame(self.b)

    def test_oversize(self):
        self.a.sendall(struct.pack("!I", MAX_FRAME + 1))
        with self.assertRaises(ValueError):
            recv_frame(self.b)
        with self.assertRaises(ValueError):
            send_frame(self.a, b"x" * (MAX_FRAME + 1))


if __name__ == "__main__":
    unittest.main()
