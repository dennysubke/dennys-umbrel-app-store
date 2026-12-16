"""Check the real HTTPS route, two independent sessions and a persistent match."""

from pathlib import Path
import json
import re
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
origin = f"https://{domain}:14321"
password, media_password = sys.stdin.read().split()
state = Path(folder)
expect.set_options(timeout=30000)


def call(context, path, body=None):
    if body is None:
        response = context.request.get("/api/" + path)
    else:
        response = context.request.post("/api/" + path, data=body)
    assert response.ok, (path, response.status)
    return response.json()


def signed_in():
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for path in ["/", "/login", "/api/health"]:
        assert client.get(path, max_redirects=0).status == 302, path
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": password},
                       headers={"Origin": f"https://{domain}"}).ok
    assert call(context, "health")["database"] == "connected"
    return context


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    host = signed_in()
    page = host.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.get_by_role("tab", name="Jellyfin")).to_be_visible()
    assert page.evaluate("window.isSecureContext")
    config = page.evaluate("window.__MESSER_SWIPE_CONFIG__")
    assert config["appPublicUrl"] == origin and not config["providerLock"]
    assert config["tmdbDefaultRegion"] == ("DE" if phase == "install" else "GB")
    page.get_by_role("tab", name="TMDB").click()
    expect(page.get_by_placeholder("TMDB API Read Access Token")).to_be_visible()
    expect(page.get_by_placeholder("Display name")).to_be_visible()
    if phase == "install":
        media = signed_in()
        assert call(media, "auth/login", {
            "provider": "jellyfin", "username": "cinema", "password": media_password,
            "config": {"serverUrl": "http://test-jellyfin:8096"}
        })["success"]
        assert call(media, "session")["provider"] == "jellyfin"
        print("Verified local Jellyfin login over the Umbrel HTTPS route")
        # A TMDB display name needs no external API request. Vote on a fixed ID
        # without sending an API token or fetching anything from the catalogue.
        member = signed_in()
        for context, name in [(host, "Ada"), (member, "Alex")]:
            assert call(context, "auth/login", {"provider": "tmdb", "username": name})["success"]
        code = call(host, "session", {"action": "create"})["code"]
        assert re.fullmatch("[A-Z0-9]{4}", code)
        assert call(member, "session", {"action": "join", "code": code})["code"] == code
        vote = {"itemId": "tmdb:movie:157336", "direction": "right", "item": {"Name": "Interstellar"}}
        assert call(host, "swipe", vote)["isMatch"] is False
        assert call(member, "swipe", vote)["isMatch"] is True
        cookie = next(c for c in host.cookies() if c["name"] == "messer-swipe-session")
        assert cookie["secure"] and cookie["httpOnly"]
        (state / "code").write_text(code)
        (state / "session.json").write_text(json.dumps(cookie))
    else:
        host.add_cookies([json.loads((state / "session.json").read_text())])
        code = (state / "code").read_text()
    assert call(host, "session")["code"] == code
    assert len(call(host, "session/members")) == 2
    assert call(host, "session/stats")["totalSwipes"] == {"left": 0, "right": 2}
    print("Verified group membership and both saved votes after", phase)
    browser.close()
