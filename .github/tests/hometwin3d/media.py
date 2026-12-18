"""Check the two fixed media routes through Umbrel's authenticated proxy."""
from http.cookiejar import MozillaCookieJar
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl
import sys
import threading
import urllib.request

directory, domain, gateway = sys.argv[1:]
origin = f"https://{domain}:13034"
jar = MozillaCookieJar(str(Path(directory) / "cookies"))
jar.load(ignore_discard=True)
opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPCookieProcessor(jar),
    urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(Path(directory) / "ca.crt"))),
)


class MediaFixture(BaseHTTPRequestHandler):
    def do_GET(self):
        for name in ("Cookie", "X-HomeTwin-Pin", "Authorization", "X-Forwarded-For", "Referer"):
            if name in self.headers:
                self.send_error(400)
                return
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Cache-Control", "public")
        self.send_header("Set-Cookie", "media_fixture=unexpected")
        self.end_headers()
        self.wfile.write(self.path.encode())


with ThreadingHTTPServer((gateway, 8123), MediaFixture) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for route, expected in (
            ("ha-camera/camera.entry", "camera_proxy/camera.entry"),
            ("ha-media/media_player.tv", "media_player_proxy/media_player.tv"),
        ):
            req = urllib.request.Request(f"{origin}/{route}?token=example",
                                         headers={"X-HomeTwin-Pin": "example", "Referer": origin})
            with opener.open(req, timeout=15) as result:
                assert result.read().decode() == f"/api/{expected}?token=example"
                assert result.headers.get("Cache-Control") == "no-store"
                assert "media_fixture=" not in str(result.headers.get_all("Set-Cookie"))
    finally:
        server.shutdown()
print("Verified image paths, query strings, credential isolation and response cookie filtering")
