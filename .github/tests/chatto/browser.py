"""Use two independent browser sessions through Umbrel's HTTPS proxy."""
import sys

from playwright.sync_api import expect, sync_playwright

origin = f"https://{sys.argv[1]}:8969"
install = sys.argv[2] == "install"
password = sys.stdin.read()
message = "The lighthouse prints are ready for pickup."
reply = "I can collect them this afternoon."
member_password = "disposable-chatto-member"


def enter_room(login, secret):
    context = browser.new_context(base_url=origin, locale="en-US", reduced_motion="reduce")
    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator('[autocomplete="username"]')).to_be_visible(timeout=30000)
    assert page.get_by_role("link", name="Create account").count() == 0
    page.locator('[autocomplete="username"]').fill(login)
    page.locator('[autocomplete="current-password"]').fill(secret)
    page.locator('[autocomplete="current-password"]').press("Enter")
    expect(page.get_by_role("link", name="Overview", exact=True)).to_be_visible(timeout=30000)
    if login == "founder":
        expect(page.get_by_role("button", name="Enable privileged mode")).to_be_visible()
    if install:
        page.get_by_role("button", name="Join", exact=True).click()
    page.get_by_role("navigation").get_by_role("link", name="# general", exact=True).first.click()
    expect(composer(page)).to_be_visible(timeout=20000)
    return page


def composer(page):
    return page.get_by_role("textbox", name="Type a message...")


def send(page, text):
    composer(page).fill(text)
    composer(page).press("Enter")


def received(page, text):
    expect(page.get_by_text(text, exact=True).first).to_be_visible(timeout=20000)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    api = browser.new_context(base_url=origin).request
    assert api.get("/readyz").json()["status"] == "ready"
    setup = api.post("/api/connect/chatto.auth.v1.ServerSetupService/CompleteSetup", data={})
    assert setup.status == 400 and setup.json()["code"] == "failed_precondition", setup.status
    assert not api.post("/api/connect/chatto.api.v1.ViewerService/GetViewer", data={}).ok
    owner = enter_room("founder", password)
    member = enter_room("river", member_password)
    if install:
        send(owner, message)
        received(member, message)
        send(member, reply)
        received(owner, reply)
        print("Verified live delivery in both directions", flush=True)
    else:
        received(owner, reply)
        received(member, message)
        owner.get_by_role("link", name="Search", exact=True).click()
        query = owner.get_by_role("textbox", name="Words, phrases, or filters...")
        query.fill("lighthouse")
        query.press("Enter")
        expect(owner.get_by_text("prints are ready", exact=False).first).to_be_visible(timeout=20000)
        print("Verified both accounts, history and rebuilt search index", flush=True)
    browser.close()
