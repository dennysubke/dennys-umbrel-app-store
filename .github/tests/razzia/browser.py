"""Play a round through Umbrel in separate manager and phone sessions."""
import base64
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

origin, phase = sys.argv[1:]
password = sys.stdin.read()
title = "River cities"
png = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
expect.set_options(timeout=20000)


def click(page, label):
    page.get_by_role("button", name=label, exact=True).click()


def play(browser, manager):
    manager.get_by_role("button", name=title).click()
    click(manager, "Start game")
    pin = manager.get_by_text(re.compile(r"^\d{6}$")).inner_text()
    expect(manager.get_by_text(origin, exact=True)).to_be_visible()
    expect(manager.get_by_role("button", name="Show QR code")).to_be_visible()

    phone = browser.new_page(base_url=origin, locale="en-US", viewport={"width": 390, "height": 844})
    frames = []

    def observe(ws):
        if urlsplit(ws.url).path.rstrip("/") == "/ws":
            ws.on("framereceived", lambda _: frames.append(True))

    phone.on("websocket", observe)
    phone.goto("/")
    phone.get_by_role("textbox", name="PIN digit 1").click()
    phone.keyboard.type(pin)
    click(phone, "Submit")
    phone.get_by_placeholder("Username here").fill("Robin")
    click(phone, "Submit")
    expect(manager.get_by_text("Robin", exact=True)).to_be_visible()
    click(manager, "Start")
    phone.get_by_role("button", name=re.compile(r"^[A-D] Bremen$")).click()
    expect(phone.get_by_text("Nice!", exact=True)).to_be_visible()
    click(manager, "Next")
    expect(phone.get_by_text("1st place")).to_be_visible()
    assert frames, "No live WebSocket traffic reached the player"
    click(manager, "Exit")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("RAZZIA_BROWSER"))
    host = browser.new_page(base_url=origin, locale="en-US")
    host.goto("/manager")
    assert host.evaluate("window.isSecureContext && location.origin") == origin
    assert host.request.post("/api/auth/manager", data={"password": "wrong"}).status == 403
    guest = host.request.post("/api/auth/session", data={}).json()
    assert guest["role"] == "player"
    for path in ("/api/quizz", "/api/results", "/api/media"):
        assert host.request.get(path, headers={"Authorization": "Bearer " + guest["token"]}).status == 401

    host.get_by_placeholder("Password").fill(password)
    click(host, "Submit")
    host.wait_for_url("**/manager/config")
    token = host.evaluate("localStorage.getItem('token')")
    api = pw.request.new_context(base_url=origin, extra_http_headers={"Authorization": "Bearer " + token})
    quiz = api.get("/api/quizz/around-the-world").json()
    assert quiz["subject"] == "Around the World" and len(quiz["questions"]) == 6

    if phase == "install":
        res = api.post("/api/media", multipart={
            "file": {"name": "dot.png", "mimeType": "image/png", "buffer": png}
        })
        assert res.status == 201
        created = api.post("/api/quizz", data={
            "gameMode": "quiz", "subject": title,
            "questions": [{"type": "single", "question": "Which city is on the Weser?",
                           "answers": ["Bremen", "Munich"], "solutions": [0], "time": 30, "cooldown": 3}],
        })
        assert created.status == 201
        host.reload()
        play(browser, host)
    else:
        expect(host.get_by_role("button", name=title)).to_be_visible()
        click(host, "Results")
        host.get_by_role("button", name=re.compile(title)).click()
        expect(host.get_by_role("row", name=re.compile("Robin.*Bremen"))).to_be_visible()

    media, = api.get("/api/media").json()["media"]
    assert host.request.get(media["url"]).body() == png
    result, = api.get("/api/results").json()["results"]
    assert result["subject"] == title and result["playerCount"] == 1
    api.dispose()
    browser.close()
    print("Verified Razzia", phase)
