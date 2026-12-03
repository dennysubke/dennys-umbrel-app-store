"""Check the forum using its HTTPS session and posting endpoints."""
import http.cookiejar
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

state = Path(os.environ["RUNNER_TEMP"]) / "discourse-test"
origin = (state / "origin").read_text().strip()
creds = json.loads((state / "app.json").read_text())["credentials"]
ssl_context = ssl.create_default_context(cafile=str(state / "ca.crt"))
client = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl_context),
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
)
headers = {"Accept": "application/json", "X-Requested-With": "XMLHttpRequest", "Origin": origin}

def request(path, data=None):
    form = urllib.parse.urlencode(data).encode() if data is not None else None
    with client.open(urllib.request.Request(origin + path, form, headers), timeout=30) as reply:
        return json.load(reply)

def update_csrf():
    headers["X-CSRF-Token"] = request("/session/csrf.json")["csrf"]

update_csrf()
request("/session", {"login": creds["defaultUsername"], "password": creds["defaultPassword"]})
user = request("/session/current.json")["current_user"]
assert user["username"] == "forumadmin" and user["admin"]
avatar = user["avatar_template"].replace("{size}", "48")
assert avatar.startswith("/letter_avatar/")
with client.open(origin + avatar, timeout=30) as reply:
    assert reply.headers.get_content_type() == "image/png" and reply.read(8) == b"\x89PNG\r\n\x1a\n"
update_csrf()
title = "Planning the first community meetup"
reply_text = "Saturday afternoon works well for our first meetup."
if sys.argv[1] == "create":
    site = request("/site.json")
    category = next(c["id"] for c in site["categories"] if c["slug"] == "general")
    post = request("/posts.json", {"title": title, "raw": "Which date should we choose for our first community meetup?", "category": category})
    topic_id = post["topic_id"]
    reply = request("/posts.json", {"topic_id": topic_id, "raw": reply_text})
    assert reply["topic_id"] == topic_id
    (state / "topic").write_text(str(topic_id))
else:
    topic = request("/t/" + (state / "topic").read_text() + ".json")
    assert topic["title"] == title
    assert any(reply_text in post["cooked"] for post in topic["post_stream"]["posts"])
    profile = request("/u/forumadmin.json")["user"]
    assert profile["email"] == "owner@forum.example.org"
    sent = request("/admin/email/test.json", {"email_address": "recipient@forum.example.org"})
    assert sent["sent_test_email_message"]
print("Administrator login and topic checks passed.")
