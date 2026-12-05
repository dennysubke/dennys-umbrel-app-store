"""Trust the Umbrel HTTPS gateway on this app's private Docker bridge."""
import os
import socket
import struct
from pathlib import Path

for route in Path("/proc/net/route").read_text().splitlines()[1:]:
    interface, destination, gateway, flags, *_ = route.split()
    if destination == "00000000" and int(flags, 16) & 2:
        os.environ["TRUSTED_PROXY_IPS"] = socket.inet_ntoa(struct.pack("<I", int(gateway, 16)))
        break
else:
    raise SystemExit("Cannot find the DroppedNeedle bridge gateway")

os.execlp("droppedneedle", "droppedneedle")
