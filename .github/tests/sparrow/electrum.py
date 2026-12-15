"""A local protocol fixture for the disposable CI host. No wallet, keys or chain data."""
import json
from pathlib import Path
import socket
import sys

out = Path(sys.argv[2])
with socket.create_server((sys.argv[1], 50001)) as listener:
    (out / "listening").touch()
    listener.settimeout(480)
    connection, _ = listener.accept()
    (out / "connected").touch()
    with connection, connection.makefile("rb") as stream:
        connection.settimeout(45)
        for line in stream:
            packet = json.loads(line)
            for request in packet if isinstance(packet, list) else [packet]:
                method = request["method"]
                print("Electrum received", method)
                if method == "blockchain.headers.subscribe":
                    (out / "subscribed").touch()
                    sys.exit(0)
                response = {"jsonrpc": "2.0", "id": request["id"]}
                if method == "server.version":
                    response["result"] = ["electrs 0.11.1", "1.4"]
                else:
                    response["error"] = {"code": -32601, "message": "Method not found"}
                connection.sendall((json.dumps(response) + "\n").encode())
    raise RuntimeError("Missing header subscription")
