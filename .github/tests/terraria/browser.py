"""Check the real dashboard, save files and PC protocol on an isolated test server."""
from pathlib import Path
import hashlib
import os
import re
import socket
import struct
import sys
from playwright.sync_api import expect, sync_playwright


def handshake(port, key):
    """Use the game protocol until the server assigns our test client a slot."""
    with socket.create_connection(("127.0.0.1", port), timeout=12) as sock:
        def send(kind, value):
            data = value.encode()
            sock.sendall(struct.pack("<HBB", 4 + len(data), kind, len(data)) + data)

        def receive():
            length, kind = struct.unpack("<HB", sock.recv(3, socket.MSG_WAITALL))
            if length > 3:
                sock.recv(length - 3, socket.MSG_WAITALL)
            return kind

        send(1, "Terraria329")
        kind = receive()
        if kind == 163:  # Terraria 1.4.6 server metadata
            kind = receive()
        assert kind == 37, kind
        send(38, key)
        assert receive() == 3
        print("Verified Terraria password prompt and slot assignment.")


domain, phase, folder = sys.argv[1:]
local = domain == "localhost"
base = "https://" + domain
url = "http://127.0.0.1:18279" if local else base + ":18279"
expect.set_options(timeout=25000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    ctx = browser.new_context(base_url=url, viewport={"width": 1360, "height": 900}, locale="en-US")
    client = ctx.request
    if not local:
        for path in ("/", "/api/status", "/download/Pinehaven"):
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                           headers={"Origin": base}).ok
    errors = []
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("/")
    assert page.evaluate("window.isSecureContext")
    assert client.post("/api/password", data={}).status == 403
    assert client.get("/api/password").status == 404

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def online(world):
        expect(page.locator("#current")).to_have_text(world)
        expect(page.locator("#state")).to_have_text("Online", timeout=380000)
        current = client.get("/api/status").json()
        assert current["state"] == "online" and current["active"] == world
        assert "password" not in current
        return current

    def password():
        click("Join game")
        click("Show password")
        expect(page.locator("#pass")).to_have_text(re.compile("[A-Za-z0-9]{16}"))
        key = page.locator("#pass").inner_text()
        click("Hide password")
        click("Overview")
        return key

    initial = online("Pinehaven")
    key = password()
    handshake(7777 if local else 7779, key)
    marker = Path(folder) / "identity.txt"
    fingerprint = hashlib.sha256(key.encode()).hexdigest()
    if phase == "install":
        marker.write_text(fingerprint)
        click("Save world")
        expect(page.locator("#toast")).to_have_text("World saved.", timeout=55000)
        click("Worlds")
        click("New world")
        page.locator("#name").fill("../invalid")
        click("Create and play")
        expect(page.locator("#error")).to_contain_text("Check")
        page.locator("#name").fill("Moonrise")
        page.locator("#mode").select_option("1")
        click("Create and play")
        expect(page.locator("#modal")).not_to_be_visible()
        online("Moonrise")
        click("Switch")
        click("Switch world")
        online("Pinehaven")
    else:
        assert marker.read_text() == fingerprint
        assert len(initial["worlds"]) == 2
        click("Worlds")
    expect(page.locator(".row")).to_have_count(2)
    with page.expect_download() as downloaded:
        page.get_by_role("link", name="Download").first.click()
    world = downloaded.value.path().read_bytes()
    assert world[4:12] == b"relogic\x02" and len(world) > 100000
    for width in (360, 1360):
        page.set_viewport_size({"width":width, "height":830})
        for tab in ("Overview", "Worlds", "Join game"):
            click(tab)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (tab, width)
    assert not errors, errors
    browser.close()
    print("Verified", phase, "with authenticated game, two worlds, download and responsive layout.")
