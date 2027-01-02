"""Check PodCore from a fresh browser on a disposable Umbrel host."""
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright


def exercise(page, anon, origin, password, phase, record):
    api = page.context.request
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert api.get("/api/state").status == 401
    if phase == "install":
        page.locator('input[type="password"]').nth(0).fill(password)
        page.locator('input[type="password"]').nth(1).fill(password)
        page.get_by_role("button", name="Continue", exact=True).click()
        page.get_by_role("button", name="Finish setup", exact=True).click()
    page.get_by_role("heading", name="Welcome back").wait_for()
    page.locator('input[type="password"]').fill(password)
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_text("Total shows", exact=True).first.wait_for()
    session = next(c for c in page.context.cookies() if c["name"] == "podcore_session")
    assert session["secure"] and session["httpOnly"]
    token = page.locator('meta[name="pod-token"]').get_attribute("content")

    def post(path, **data):
        reply = api.post("/api/" + path, headers={"Origin": origin, "X-PodCore-Token": token}, data=data)
        assert reply.ok, (path, reply.status)
        return reply.json()

    state = api.get("/api/state").json()
    assert state["stats"]["downloaded"] == 1 and state["shows"][0]["title"] == "Field Notes"
    opml = ET.fromstring(api.get("/api/opml/export").body())
    assert opml.find(".//outline[@xmlUrl='https://example.org/podcore/feed.xml']") is not None
    if phase == "install":
        post("auto", id=1, enabled=True)
        post("position", id=1, position=5, duration=15)
        post("download-pause", paused=True)
        post("download", id=2)
        assert api.get("/api/state").json()["stats"]["waiting"] == 1
        post("cancel", id=2)
        post("download-pause", paused=False)
        url = post("private-feed", id=1, action="generate")["url"]
        assert url.startswith(origin + "/rss/1/")
        record.write_text(url)
    else:
        assert state["shows"][0]["auto"] and state["stats"]["queued"] == 0
        assert state["listening"][0]["position"] == 5
        page.get_by_text("A quiet morning", exact=True).first.wait_for()
        url = record.read_text()
    rss = anon.get(url, max_redirects=0)
    assert rss.status == 200 and "application/rss+xml" in rss.headers["content-type"], rss.status
    enclosures = ET.fromstring(rss.body()).findall("channel/item/enclosure")
    assert len(enclosures) == 1
    audio = enclosures[0].get("url")
    assert audio.startswith(url.rsplit("/", 1)[0] + "/audio/")
    assert anon.head(audio).headers["content-length"] == "240044"
    for client, source in [(anon, audio), (api, "/audio/1")]:
        chunk = client.get(source, headers={"Range": "bytes=0-3"})
        assert chunk.status == 206 and chunk.body() == b"RIFF"
    if phase == "restart":
        post("private-feed", id=1, action="revoke")
        assert anon.get(url, max_redirects=0).status == 404
        assert anon.get(audio, max_redirects=0).status == 404
        record.unlink()
    print("Verified sign-in, library, OPML, private RSS and byte ranges on " + phase)


def main():
    domain, phase, folder = sys.argv[1:]
    if (os.getenv("GITHUB_ACTIONS") != "true" or phase not in ("install", "restart")
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain)):
        raise SystemExit(2)
    os.umask(0o077)
    owner, password = sys.stdin.readline().strip(), sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":18896"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin)
        anon = pw.request.new_context(base_url=origin)
        for path in ("/", "/api/auth", "/api/state", "/api/private-feed?id=1", "/audio/1"):
            reply = anon.get(path, max_redirects=0)
            assert reply.status in (301, 302, 303, 307, 308) and "/app-auth" in reply.headers["location"], path
        assert anon.get("/rss/1/invalid/feed.xml", max_redirects=0).status == 404
        assert ctx.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(30000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        exercise(page, anon, origin, password, phase, Path(folder) / "feed")
        browser.close()


if __name__ == "__main__":
    main()
