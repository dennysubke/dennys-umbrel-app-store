"""Use the published HTTPS MCP route without a browser session."""

import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

origin, directory, task = sys.argv[1:]
fixture = Path(directory)
client = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(fixture / "ca.crt"))),
)
headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "umbrel-ci", "version": "1"},
}}


def send(payload, path="/mcp"):
    request = urllib.request.Request(origin + path, data=json.dumps(payload).encode(), headers=headers)
    with client.open(request, timeout=15) as response:
        body = response.read().decode()
        if response.headers.get_content_type() == "text/event-stream":
            body = next(line[5:].strip() for line in body.splitlines() if line.startswith("data:") and line[5:].strip().startswith("{"))
        return response.headers, json.loads(body) if body else {}


for path in ("/mcp", "/mcp/"):
    for token in ("", "Bearer invalid"):
        if token:
            headers["Authorization"] = token
        else:
            headers.pop("Authorization", None)
        try:
            send(hello, path)
        except urllib.error.HTTPError as error:
            assert error.code == 401, error.code
        else:
            raise AssertionError("MCP accepted an unauthenticated request")

password = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
headers["Authorization"] = "Bearer " + password
reply_headers, reply = send(hello)
headers["Mcp-Session-Id"] = reply_headers["Mcp-Session-Id"]
headers["MCP-Protocol-Version"] = reply["result"]["protocolVersion"]
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
_, tools = send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
assert "update_task" in [tool["name"] for tool in tools["result"]["tools"]]
_, result = send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
    "name": "update_task",
    "arguments": {"id": f"release#{task}", "status": "review", "comment": "Ready for review"},
}})
assert not result["result"].get("isError"), result
