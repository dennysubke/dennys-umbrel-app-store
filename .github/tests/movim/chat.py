"""Check two independent XMPP accounts through Movim's real HTTPS and WebSocket entry point."""
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright


origin = os.environ["MOVIM_ORIGIN"]
domain = "xmpp.movim.test"
message = "The reading group meets at the library on Friday."


def open_conversation(browser, user, peer):
    context = browser.new_context(base_url=origin)
    context.add_cookies([{"name": "other_app_preference", "value": "dark", "url": origin}])
    page = context.new_page()
    page.set_default_timeout(30_000)
    page.on("pageerror", lambda error: print(f"{user} script error: {error}", flush=True))
    page.on("requestfailed", lambda req: print(f"{user}: {urlsplit(req.url).path} {req.failure}", flush=True))
    page.on("response", lambda res: print(f"{user}: {res.status} {urlsplit(res.url).path}", flush=True) if res.status >= 400 else None)
    page.on("websocket", lambda ws: print(f"{user}: WebSocket {urlsplit(ws.url).path}", flush=True))
    page.add_locator_handler(
        page.locator("#onboarding"),
        lambda: page.locator('button[onclick*="Onboarding_ajaxEnableRestricted"]').click(),
    )
    page.goto("/login", wait_until="domcontentloaded")
    submit = page.locator('form[name="login"] input[type="submit"]')
    try:
        expect(submit).to_be_enabled(timeout=60_000)
    except AssertionError:
        print(page.evaluate("""() => ({doc: document.readyState, base: window.BASE_URI,
            socket: window.MovimWebsocket?.connection?.readyState,
            scripts: Array.from(document.scripts, s => s.src).filter(Boolean)})"""), flush=True)
        raise
    assert page.evaluate("isSecureContext && MovimWebsocket.connection.url === 'wss://' + location.host + '/ws/'")
    page.locator("#username").fill(f"{user}@{domain}")
    page.locator("#password").fill(f"disposable-{user}-ci")
    submit.click()
    try:
        page.wait_for_url(re.compile(r"/(news|chat)(?:[/?#]|$)"), wait_until="domcontentloaded", timeout=60_000)
    except PlaywrightTimeout:
        print(f"{user}: {page.url}", page.locator("body").inner_text()[:750], flush=True)
        for path in ["/login?check=1", "/configuration?check=2", "/system?check=3"]:
            response = context.request.get(path)
            print(f"{user} HTTP check: {path} -> {response.status} {response.url} cache={response.headers.get('x-cache')}", flush=True)
        print(f"{user} cookie names:", [item["name"] for item in context.cookies()], flush=True)
        print(page.evaluate("""() => ({user: window.USER_JID, ready: document.readyState,
            socket: window.MovimWebsocket?.connection?.readyState, quick: window.Login?.isQuick()})"""), flush=True)
        raise
    page.wait_for_function("typeof USER_JID !== 'undefined'")
    assert page.evaluate("window.USER_JID") == f"{user}@{domain}"
    page.goto(f"/chat/{peer}@{domain}", wait_until="domcontentloaded")
    expect(page.locator("#chat_textarea")).to_be_visible(timeout=60_000)
    return page


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    sam = open_conversation(browser, "sam", "robin")
    if sys.argv[1] == "send":
        robin = open_conversation(browser, "robin", "sam")
        composer = robin.locator("#chat_textarea")
        composer.fill(message)
        composer.press("Enter")
    expect(sam.get_by_text(message, exact=True).first).to_be_visible(timeout=60_000)
    browser.close()
