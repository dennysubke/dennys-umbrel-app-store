"""Check A records directly on this fixture, without an external DNS dependency."""

import socket
import struct
import sys
import time

address = (sys.argv[1], int(sys.argv[2]))


def check(name, kind, expected):
    labels = b"".join(bytes([len(c)]) + c.encode("ascii") for c in name.split("."))
    question = struct.pack("!6H", 0x7A1E, 0x0100, 1, 0, 0, 0) + labels + b"\0\0\1\0\1"
    with socket.socket(socket.AF_INET, kind) as client:
        client.settimeout(3)
        client.connect(address)
        if kind == socket.SOCK_STREAM:
            client.sendall(struct.pack("!H", len(question)) + question)
            with client.makefile("rb") as stream:
                size, = struct.unpack("!H", stream.read(2))
                reply = stream.read(size)
        else:
            client.send(question)
            reply = client.recv(4096)
    ident, flags, questions, answers, _, _ = struct.unpack("!6H", reply[:12])
    assert ident == 0x7A1E and flags & 0x800F == 0x8000
    assert questions == answers == 1 and reply[12:len(question)] == question[12:]
    pos = len(question)
    end = pos + 2 if reply[pos] & 0xC0 == 0xC0 else reply.index(b"\0", pos) + 1
    rtype, rclass, _, size = struct.unpack("!HHIH", reply[end:end+10])
    assert (rtype, rclass, size) == (1, 1, 4)
    assert socket.inet_ntoa(reply[end+10:end+14]) == expected


for protocol in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
    for attempt in range(10):
        try:
            check("nas.home.arpa", protocol, "192.168.10.32")
            check("tracker.example.net", protocol, "0.0.0.0")
            break
        except (OSError, AssertionError):
            if attempt == 9:
                raise
            time.sleep(1)
