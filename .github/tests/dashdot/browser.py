"""Check the real dashboard, Umbrel login and live Socket.IO events over HTTPS."""
import json
import os
import sys
import time
from collections import Counter
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28401"
owner = sys.stdin.readline().strip()
expect.set_options(timeout=45000)
counts = Counter()
info = {}
storage = []
polling = []


def received(frame):
    # Socket.IO event packets carry the event name and the payload as JSON.
    if not isinstance(frame, str) or not frame.startswith("42["):
        return
    event, data = json.loads(frame[2:])[:2]
    if event == "static-info":
        info.update(data)
    if event == "cpu-load" and data and all(0 <= core["load"] <= 100 for core in data):
        counts["cpu"] += 1
    if event == "ram-load" and data > 0:
        counts["ram"] += 1
    if event == "network-load" and min(data["up"], data["down"]) >= 0:
        counts["network"] += 1
    if event == "storage-load" and isinstance(data, list):
        storage[:] = data
        counts["storage"] += 1


def keep_poll(request):
    if request.method == "GET" and urlsplit(request.url).path == "/socket/" and "transport=polling" in request.url:
        polling.append(request)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1706, "height": 900})
    client = pw.request.new_context(base_url=origin)
    for target in ("/", "/info", "/socket/?EIO=4&transport=polling"):
        response = client.get(target, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], target
    assert context.request.post(base + "/trpc/user.login",
                                data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.on("websocket", lambda socket: socket.on("framereceived", received))
    page.on("requestfinished", keep_poll)
    page.on("pageerror", lambda e: print("Page error", e.name))
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Dashdot").click()
        page.wait_for_url(origin + "/")
    assert urlsplit(page.url).scheme == "https"
    expect(page).to_have_title("Dashdot" if phase == "install" else "RestartCheck")
    for section in ("Processor", "Memory", "Storage", "Network"):
        expect(page.get_by_text(section, exact=True).first).to_be_visible()
    for path in ("/info", "/config", "/load/cpu"):
        assert context.request.get(path, max_redirects=0).status == 404, path
    cores = page.get_by_title("Show All Cores", exact=True)
    cores.click()
    expect(cores).to_have_attribute("aria-checked", "true")
    page.get_by_title("Dark Mode", exact=True).click()
    expect(page.locator(".recharts-surface").first).to_be_visible()
    # One-minute disk readings are normally in the initial Engine.IO poll.
    # Inspect the snapshot before reloading discards the response bodies.
    page.remove_listener("requestfinished", keep_poll)
    for request in polling:
        response = request.response()
        if response and response.ok:
            for packet in response.text().split("\x1e"):
                received(packet)
    assert info["ram"]["size"] > 0 and info["cpu"]["threads"] > 0
    assert info["config"]["server"]["enable_integrations"] is False
    assert info["config"]["network"]["speed_test"]["from_path"] == "/app/no-speedtest.json"
    drives = info["storage"]
    print("Storage entries", len(drives), "with usage", sum(value >= 0 for value in storage))
    assert counts["storage"] and len(storage) == len(drives) > 0
    assert all(drive["size"] > 0 for drive in drives)
    # Native drive auto-detection is exercised directly in native.sh.
    # This guest uses a Docker overlay with no matching block device.
    assert any(not d.get("virtual") for d in drives)
    if phase == "restart":
        index = next(i for i, d in enumerate(drives) if d.get("virtual") and d["mounts"] == ["/"])
        expected = int(os.environ["GUEST_SIZE"])
        assert abs(drives[index]["size"] - expected) < 1024 * 1024
        assert 0 < storage[index] <= drives[index]["size"]
        page.get_by_title("Split View", exact=True).click()
        expect(page.get_by_text("GuestVolume", exact=False).first).to_be_visible()
        print("Verified guest filesystem capacity and nonzero usage in split view")
    counts.clear()
    page.reload(wait_until="domcontentloaded")
    expect(cores).to_have_attribute("aria-checked", "true")
    deadline = time.monotonic() + 40
    while min(counts[k] for k in ("cpu", "ram", "network")) < 3 and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    print("Validated live frames on", phase, dict(counts))
    assert min(counts[k] for k in ("cpu", "ram", "network")) >= 3
    assert "NaN" not in page.locator("body").inner_text()
    browser.close()
