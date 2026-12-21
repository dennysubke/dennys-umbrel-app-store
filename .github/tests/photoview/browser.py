"""Exercise the actual Photoview forms, scan and saved favorite through Umbrel."""
import sys
import time
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18960"
owner, password = sys.stdin.read().splitlines()


def graphql(query, **variables):
    response = client.post("/api/graphql", data={"query": query, "variables": variables},
                           headers={"Origin": origin}, max_redirects=0)
    assert response.ok, response.status
    body = response.json()
    assert not body.get("errors"), [e.get("message", "")[:120] for e in body["errors"]]
    return body["data"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/graphql", "/timeline"]:
        redirect = client.get(route, max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    initial = graphql("{ siteInfo { initialSetup } }")["siteInfo"]["initialSetup"]
    assert initial == (phase == "setup")
    page = context.new_page()
    assert page.goto("/", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.wait_for_url("**/initialSetup" if initial else "**/login")
    page.locator('input[name="username"]').fill("curator")
    page.locator('input[name="password"]').fill(password)
    if initial:
        page.locator('input[name="rootPath"]').fill("/photos")
    page.locator('input[type="submit"]').click()
    page.wait_for_url("**/timeline")
    user = graphql("{ myUser { username admin rootAlbums { filePath } } }")["myUser"]
    assert user["admin"] and user["username"] == "curator"
    assert user["rootAlbums"] == [{"filePath": "/photos"}]
    print("Signed in through the browser after", phase)
    if initial:
        page.goto("/settings")
        page.get_by_role("button", name="Scan all users", exact=True).click()
    for _ in range(60):
        media = graphql("{ myMedia { id path favorite album { title } thumbnail { url } } }")["myMedia"]
        if len(media) == 1 and media[0]["thumbnail"]:
            break
        time.sleep(2)
    assert len(media) == 1 and media[0]["thumbnail"]
    photo = media[0]
    assert photo["path"] == "/photos/Trip/sample.png" and photo["album"]["title"] == "Trip"
    thumbnail = urljoin(origin, photo["thumbnail"]["url"])
    assert thumbnail.startswith(origin + "/api/")
    preview = client.get(thumbnail, max_redirects=0)
    assert preview.ok and preview.headers["content-type"].startswith("image/") and len(preview.body()) > 100
    if initial:
        assert not photo["favorite"]
        saved = graphql("mutation($id: ID!) { favoriteMedia(mediaId: $id, favorite: true) { id } }",
                        id=photo["id"])
        assert saved["favoriteMedia"]["id"] == photo["id"]
    else:
        assert photo["favorite"]
    print("Verified the album, thumbnail and favorite after", phase)
    browser.close()
