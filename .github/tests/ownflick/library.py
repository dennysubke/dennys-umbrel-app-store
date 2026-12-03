"""Exercise the installed app through the address and password shown by Umbrel."""
from http.cookiejar import CookieJar
import json
import os
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

browser = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
origin = os.environ["OWNFLICK_URL"]
password = os.environ["OWNFLICK_PASSWORD"]


def get(path, **kwargs):
    return browser.open(Request(origin + path, **kwargs), timeout=15)


try:
    get("/api/library/items")
except HTTPError as error:
    assert error.code == 401
else:
    raise AssertionError("Library API allowed access before login")

login = get("/login").read().decode()
token = re.search(r'name="_csrf_token" value="([^"]+)"', login)[1]
form = urlencode({"password": password, "_csrf_token": token}).encode()
home = get("/login", data=form).read().decode()
session_token = re.search(r'<meta name="csrf-token" content="([^"]+)"', home)[1]
headers = {"X-CSRF-Token": session_token}
for path in ["/flow", "/library", "/radio", "/collections"]:
    assert "<title>OwnFlick" in get(path).read().decode()

result = json.load(get("/api/library/sync", data=b"", headers=headers))
assert result["success"]
items = json.load(get("/api/library/items"))["data"]["items"]
photos = {item["name"].split("/")[-1]: item for item in items}
for name in ["coast.jpg", "archive.jpg"]:
    photo = photos[name]
    assert get(photo["media_url"]).read(2) == b"\xff\xd8"
    assert get(photo["thumb_url"]).headers.get_content_type().startswith("image/")
favorite_url = "/api/favorite/coast.jpg"
if sys.argv[1] == "save":
    assert json.load(get(favorite_url, data=b"", headers=headers))["favorite"]
    saved = json.load(get("/api/collections", data=b'{"name":"Coast trip"}',
                          headers={**headers, "Content-Type": "application/json"}))
    assert saved["success"]
assert json.load(get(favorite_url))["favorite"]
collections = json.load(get("/api/collections"))["data"]["items"]
assert any(item["name"] == "Coast trip" for item in collections)
print("Login, media serving, thumbnails, favorites and collections passed.")
