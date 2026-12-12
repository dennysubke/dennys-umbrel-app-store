"""Exercise the host and a separate guest in a clean, disposable installation."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(os.environ["LIBREHOLD_TEST_STATE"])
origin = os.environ["LIBREHOLD_ORIGIN"]
credentials = json.loads((root / "credentials.json").read_text())
first = sys.argv[1] == "install"
game = "Northwind Valley"
expect.set_options(timeout=20000)


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("LIBREHOLD_BROWSER"))
    host = browser.new_page(locale="en-US")
    host.goto(origin + "/")
    expect(button(host, "Play now").first).to_be_visible()
    assert host.request.get(origin + "/api/v1/admin/worlds").status == 401
    host.goto(origin + "/login")
    host.locator("#login-name").fill(credentials["defaultUsername"])
    host.locator("#login-password").fill(credentials["defaultPassword"])
    button(host, "Log in").click()
    expect(host.get_by_role("link", name="Admin panel")).to_be_visible()
    assert host.request.get(origin + "/api/v1/admin/worlds").ok
    session = next(c for c in host.context.cookies() if c["name"] == "lh_session")
    assert session["secure"] and session["httpOnly"]
    print("Signed in with the app credentials and checked the admin session", flush=True)

    host.goto(origin + "/lobby")
    if first:
        button(host, "Host a game").click()
        host.locator("#host-name").fill(game)
        host.locator("#host-seats").fill("4")
        button(host, "Create the game").click()
    panel = host.locator(".host-panel")
    expect(panel.get_by_role("heading", name=game)).to_be_visible()
    invite = panel.locator("input[readonly]").input_value()
    assert invite.startswith(origin + "/join/")
    button(host, "Show QR code").click()
    expect(panel.locator("svg.qr")).to_be_visible()
    world_id = host.request.get(origin + "/api/v1/worlds").json()["hosted"]["worldId"]
    url = f"{origin}/game/?world={world_id}"
    guest_state = root / "guest.json"
    guest = browser.new_page(locale="en-US", storage_state=None if first else guest_state)
    received = []

    def observe(socket):
        if urlsplit(socket.url).path == "/api/v1/live":
            socket.on("framereceived", lambda msg: received.append(json.loads(msg)["type"]))

    guest.on("websocket", observe)
    guest.goto(invite if first else url)
    guest.wait_for_url(url)
    if first:
        expect(guest.locator("#waiting-title")).to_be_visible()
        host.reload()
        button(host, "Start").click()
        expect(guest.locator("#waiting-title")).to_be_hidden()
        guest.context.storage_state(path=guest_state)
    for _ in range(100):
        if "hello" in received:
            break
        guest.wait_for_timeout(200)
    assert "hello" in received, "No live game connection"
    assert guest.request.get(origin + "/api/v1/admin/worlds").status == 403
    state = guest.request.get(f"{origin}/api/v1/worlds/{world_id}/state").json()
    assert state["worldName"] == game and not state["paused"] and state["villages"]
    identity = [world_id, state["me"], sorted(state["villages"])]
    if first:
        (root / "game.json").write_text(json.dumps(identity))
    else:
        assert identity == json.loads((root / "game.json").read_text())
    print(sys.argv[1], "passed for invites, player access, live updates and village state")
    if first:
        visitor = browser.new_page(locale="en-US")
        visitor.goto(origin + "/")
        button(visitor, "Play now").first.click()
        visitor.wait_for_url(origin + "/game/?world=*")
        instant_id = int(parse_qs(urlsplit(visitor.url).query)["world"][0])
        response = visitor.request.get(f"{origin}/api/v1/worlds/{instant_id}/state")
        assert instant_id != world_id and response.json()["villages"]
        print("A separate guest started an instant game")
    browser.close()
