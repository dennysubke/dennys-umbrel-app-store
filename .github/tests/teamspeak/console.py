"""Loopback test only. No TeamSpeak binary or license acceptance required."""
import importlib.machinery
import importlib.util
import json
import os
import socketserver
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

os.environ.update(TS_HOST="umbrel.local", TS_QUERY_PASSWORD="test-only")
source = Path("denny-teamspeak/server.py.template")
loader = importlib.machinery.SourceFileLoader("console", str(source))
console = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(console)


class Query(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"TS3\n\rWelcome to the TeamSpeak 3 ServerQuery interface.\n\r")
        for raw in self.rfile:
            line = raw.decode().strip()
            verb, _, args = line.partition(" ")
            params = console.fields(args)
            result = ""
            if verb == "login":
                assert params == {"client_login_name": "serveradmin", "client_login_password": "test-only"}
            elif verb == "serverlist":
                if not self.server.created:
                    self.wfile.write(b"error id=1281 msg=empty\n\r")
                    continue
                result = "virtualserver_id=1 virtualserver_port=9990"
            elif verb == "servercreate":
                assert params["virtualserver_weblist_enabled"] == "0"
                assert params["virtualserver_password"] == "a sample|pass"
                assert params["virtualserver_port"] == "9990"
                self.server.created = True
                result = "sid=1 virtualserver_port=9990 token=example"
            elif verb == "use":
                assert params == {"port": "9990"}
            elif verb == "serverinfo":
                result = (r"virtualserver_name=Voice\sHub virtualserver_uptime=8073 "
                          "virtualserver_maxclients=32 virtualserver_flag_password=1")
            elif verb == "channellist":
                result = "|".join(self.server.rooms)
            elif verb == "clientlist":
                result = "cid=1 client_type=1 client_nickname=serveradmin|cid=1 client_type=0 client_nickname=Sam"
            elif verb == "servergrouplist":
                result = r"sgid=6 type=1 name=Server\sAdmin|sgid=8 type=1 name=Guest"
            elif verb == "privilegekeylist":
                result = r"token=guest token_type=0 token_id1=8|token=ab\/cd= token_type=0 token_id1=6"
            elif verb == "channelcreate":
                self.server.rooms.append("cid=%d " % (len(self.server.rooms) + 1) + args)
            elif verb == "serveredit":
                assert params == {"virtualserver_password": "changed password"}
            else:
                raise AssertionError(verb)
            if result:
                self.wfile.write((result + "\n\r").encode())
            self.wfile.write(b"error id=0 msg=ok\n\r")


def start():
    temp = tempfile.TemporaryDirectory()
    console.ACCEPTED = Path(temp.name) / "fixture"
    query = socketserver.ThreadingTCPServer(("127.0.0.1", 10011), Query)
    query.created = False
    query.rooms = ["cid=1 channel_name=Lobby"]
    http = console.ThreadingHTTPServer(("127.0.0.1", 0), console.Handler)
    for service in query, http:
        threading.Thread(target=service.serve_forever, daemon=True).start()
    return temp, query, http, "http://127.0.0.1:%s" % http.server_port


if __name__ == "__main__":
    temp, query, http, base = start()

    def call(path, body=None, expected=200, headers=None):
        opts = {"X-TeamSpeak-Console": "1", "Content-Type": "application/json"} if headers is None else headers
        req = urllib.request.Request(base + "/api/" + path,
                                     None if body is None else json.dumps(body).encode(), opts)
        try:
            res = urllib.request.urlopen(req, timeout=7)
        except urllib.error.HTTPError as error:
            res = error
        assert res.status == expected, (path, res.status, res.read())
        return json.load(res)

    assert call("status") == {"stage": "license"}
    call("accept", {"accepted": True}, 403, {})
    call("accept", {"accepted": False}, 400)
    call("key", {}, 400)
    assert not console.ACCEPTED.exists()
    call("accept", {"accepted": True})
    assert call("status") == {"stage": "create"}
    call("create", {"name": "Voice Hub", "password": ""}, 400)
    call("create", {"name": "Voice Hub", "password": "a sample|pass"})
    call("create", {}, 400)
    call("channel", {"name": "bad\nname"}, 400)
    call("channel", {"name": "A / B | C", "topic": "Test topic"})
    call("password", {"password": "changed password"})
    state = call("status")
    assert state["name"] == "Voice Hub" and state["protected"] and state["address"] == "umbrel.local:9990"
    assert state["channels"][0]["members"] == ["Sam"]
    assert state["channels"][1]["name"] == "A / B | C"
    assert "token" not in json.dumps(state)
    assert call("key", {}) == {"key": "ab/cd="}
    for service in http, query:
        service.shutdown()
        service.server_close()
    temp.cleanup()
    print("Verified setup, private keys, protocol escaping, channel creation and password changes.")
