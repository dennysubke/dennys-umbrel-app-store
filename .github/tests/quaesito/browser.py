"""Run a quiz from the Umbrel dashboard and join in a second browser context."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

origin, phase, directory = sys.argv[1:]
state = Path(directory)
expect.set_options(timeout=30000)


def login(page):
    page.goto(origin + "/admin")
    page.wait_for_url(re.compile(r"/app-auth/?[?]"))
    page.locator('input[type="password"]').fill((state / "owner").read_text().strip())
    page.get_by_role("button", name=re.compile("Open Quaesito", re.I)).click()
    page.wait_for_url(origin + "/admin")
    page.locator('input[type="password"]').fill((state / "admin").read_text().strip())
    page.get_by_role("button", name="Log in", exact=True).click()
    page.locator(".list-row").first.wait_for()
    return page.evaluate("localStorage.getItem('quaesito.admin')")


def check(browser):
    host = browser.new_page(base_url=origin, locale="en-US")
    phone = browser.new_page(base_url=origin, locale="en-US", viewport={"width": 390, "height": 844})
    # The handset has no Umbrel cookies. Only the player routes should be public.
    for path in ("/admin", "/api/admin/quizzes", "/import", "/export/test", "/host/123456"):
        reply = phone.request.get(path, max_redirects=0)
        assert reply.status == 302 and "/app-auth" in reply.headers["location"], path

    token = login(host)
    assert re.fullmatch("[a-f0-9]{32}", token)
    assert host.request.get("/docs/").ok
    assert not host.request.post("/api/admin/quizzes", data={"token": "invalid"}).ok

    def admin(route, **fields):
        result = host.request.post("/api/admin/" + route, data=dict(token=token, **fields))
        assert result.ok, (route, result.status)
        return result.json()

    quizzes = admin("quizzes")
    if phase == "restart":
        saved = json.loads((state / "game").read_text())
        assert any(q["id"] == saved["id"] for q in quizzes)
        assert any(s["code"] == saved["code"] for s in admin("sessions"))
        assert phone.request.post("/api/game/info", data={"code": saved["code"]}).json() == "Demo quiz"
        assert host.request.get("/media/" + saved["media"]).ok
        return

    demo, = quizzes
    assert demo["question_count"] == 8 and len(admin("library")) > 2600
    bundle = host.request.get("/export/" + demo["id"], params={"token": token}).body()
    assert bundle.startswith(b"PK")
    assert host.request.post("/import?token=invalid", data=bundle).status == 401
    result = host.request.post("/import", params={"token": token}, data=bundle)
    assert result.ok, ("import", result.status)
    copy = json.loads(result.text().splitlines()[-1])["Done"]["Imported"]
    quiz = admin("quiz/get", id=copy)
    media = quiz["questions"][0]["image"]
    assert host.request.get("/media/" + media).ok
    code = admin("session/start", quiz_id=copy)
    assert re.fullmatch(r"\d{6}", code)
    host.goto("/host/" + code)
    expect(host.locator(".join-url")).to_have_text(origin + "/join/" + code)
    expect(host.locator(".qr svg")).to_be_visible()

    frames = []

    def observe(ws):
        if urlsplit(ws.url).path == "/api/ws/player":
            ws.on("framereceived", lambda _: frames.append(True))

    phone.on("websocket", observe)
    phone.goto("/join/" + code)
    phone.get_by_placeholder("The Quizzly Bears").fill("Night Owls")
    phone.locator("button[type=submit]").click()
    expect(host.locator(".team-chip")).to_contain_text("Night Owls")
    host.get_by_role("button", name="Start the quiz").click()
    host.get_by_role("button", name="Next question").click()
    # Each team sees a different order. Choose Saturn by its fixed answer ID.
    phone.locator(".phone-answer.a1").click()
    expect(phone.locator(".result.good")).to_contain_text("Correct!")
    assert frames
    expect(host.locator(".standing .score").first).to_have_text(re.compile("[1-9][0-9]*"))
    (state / "game").write_text(json.dumps({"id": copy, "code": code, "media": media}))


with sync_playwright() as pw:
    instance = pw.chromium.launch()
    check(instance)
    instance.close()
print("Verified Quaesito", phase)
