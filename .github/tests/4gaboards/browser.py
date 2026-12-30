"""Exercise the browser session, socket updates and storage on an isolated test host."""
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def verify(page, origin, password, state, first):
    api = page.context.request
    headers = {"Origin": origin, "X-4gaBoards-Request": "1"}

    def call(path, **kwargs):
        response = api.fetch("/api/" + path, method="POST" if kwargs else "GET",
                             headers=headers, **kwargs)
        assert response.ok, (path, response.status)
        return response.json()["item"]

    assert call("core-settings-public")["registrationEnabled"] is False
    page.locator("input[name=emailOrUsername]").fill("admin")
    page.locator("input[name=password]").fill(password)
    page.locator('button[title="Log in"]').click()
    expect(page.locator('div[title="Dashboard"]')).to_be_visible(timeout=45000)
    assert call("users/me")["isAdmin"]
    assert any(c["name"] == "accessToken" and c["httpOnly"] and c["secure"]
               for c in page.context.cookies(origin))

    card_name = "Record the dawn chorus"
    attachment = b"Meet at the trailhead at 06:00"
    if first:
        project = call("projects", data={"name": "Field notes"})["id"]
        board = call(f"projects/{project}/boards", data={
            "name": "Alpine Atlas", "position": 65535, "isGithubConnected": False,
        })["id"]
        column = call(f"boards/{board}/lists", data={
            "name": "Fieldwork", "position": 65535, "isCollapsed": False,
        })["id"]
    else:
        board, card, download = json.loads(state.read_text())

    sockets = []
    page.on("websocket", lambda ws: sockets.append(ws.url.split("?")[0]))
    page.goto("/boards/" + board)
    expect(page.get_by_text("Fieldwork", exact=True).first).to_be_visible(timeout=45000)
    assert any(s.startswith("wss://") and "/socket.io/" in s for s in sockets)

    if first:
        # A separate HTTP request must appear in this tab without a refresh.
        card = call(f"lists/{column}/cards", data={"name": card_name, "position": 65535})["id"]
        expect(page.get_by_text(card_name, exact=True).first).to_be_visible(timeout=15000)
        call(f"cards/{card}/tasks", data={"name": "Pack binoculars", "position": 65535})
        upload = call(f"cards/{card}/attachments", multipart={
            "file": {"name": "meeting.txt", "mimeType": "text/plain", "buffer": attachment},
        })
        download = upload["url"]
        assert download.startswith(origin + "/attachments/")
        state.write_text(json.dumps([board, card, download]))

    expect(page.get_by_text(card_name, exact=True).first).to_be_visible(timeout=15000)
    page.goto("/cards/" + card)
    expect(page.get_by_text("Pack binoculars", exact=True).first).to_be_visible(timeout=30000)
    response = api.get(download, max_redirects=0)
    assert response.ok and response.body() == attachment
    print("Verified board, live connection, task and attachment")


def main():
    domain, phase, fixture = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner, initial = (sys.stdin.readline().strip() for _ in range(2))
    base = "https://" + domain
    origin = base + ":8494"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        redirect = api.get("/", max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, origin, initial, Path(fixture) / "board.json", phase == "install")
        browser.close()


if __name__ == "__main__":
    main()
