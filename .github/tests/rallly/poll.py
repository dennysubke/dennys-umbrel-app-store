"""Create and vote from separate browsers, then check the poll after restart."""
import base64
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

origin = os.environ["RALLLY_ORIGIN"]
state = Path(os.environ["RALLLY_TEST_STATE"])
title = "Friday board game night"
voter = "Robin Lane"
mailbox = "organizer@example.org"
expect.set_options(timeout=30000)


def upload_avatar(page):
    # A 64-pixel PNG fixture. Rallly crops and encodes the uploaded image.
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAIAAAAlC+aJAAAAa0lEQVR42u3asQ3AIAwAQUBMkYFCCaPSZqAwR1aIUiA5uq9d+CSXzv28U+RKCh4AAAAAAAAAAEDg6vvReR3b1hptOSEAAAAAAAAAAAAAAAAAAAAAAAAAgP8CsmcPAAAAAAAAAAAAAAAAgG89lJcGdTeZsYkAAAAASUVORK5CYII=")
    page.goto(origin + "/settings/profile")
    with page.expect_file_chooser() as picker:
        page.get_by_role("button", name=re.compile("Choose", re.I)).click()
    picker.value.set_files({
        "name": "calendar.png", "mimeType": "image/png", "buffer": png,
    })
    dialog = page.get_by_role("dialog")
    with page.expect_response(lambda res: res.request.method == "PUT" and "/api/storage/" in res.url) as transfer:
        dialog.get_by_role("button", name="Upload").click()
    assert transfer.value.ok, transfer.value.status
    expect(dialog).to_be_hidden()
    avatar = page.locator('img[src*="/api/storage/avatars/"]').first
    expect(avatar).to_be_visible()
    asset = urlsplit(avatar.get_attribute("src")).path
    response = page.goto(origin + asset)
    assert response.ok and response.headers["content-type"].startswith("image/")
    (state / "avatar.json").write_text(json.dumps({
        "path": asset, "sha256": hashlib.sha256(response.body()).hexdigest(),
    }))


def create(browser):
    host = sign_in(browser)
    upload_avatar(host)
    host.goto(origin + "/new", wait_until="domcontentloaded")
    name = host.get_by_label(re.compile("title|event", re.I))
    expect(name).to_be_editable()
    host.get_by_title("Next month").click()
    for day in ("7", "15"):
        host.get_by_text(day, exact=True).first.click()
    name.fill(title)
    host.get_by_role("switch", name=re.compile("require email", re.I)).click()
    host.get_by_role("button", name="Create poll", exact=True).click()
    dialog = host.get_by_role("dialog", name="Share")
    invite = dialog.get_by_text(re.compile(r"^https?://.*/invite/"))
    expect(invite).to_be_visible(timeout=30000)
    link = invite.inner_text()
    assert link.startswith(origin + "/invite/"), link
    (state / "invite").write_text(link)

    guest = browser.new_page(locale="en-US")
    guest.goto(link)
    expect(guest.get_by_role("heading", name=title)).to_be_visible()
    guest.get_by_test_id("vote-selector").first.click()
    guest.get_by_role("button", name="Continue", exact=True).click()
    guest.get_by_placeholder("Jessie Smith").fill(voter)
    guest.get_by_role("button", name="Save availability").click()
    expect(guest.get_by_text("Your response has been saved")).to_be_visible()
    guest.get_by_role("button", name="Back to poll").click()
    expect(guest.get_by_text(voter, exact=True).first).to_be_visible()


def reopen(browser):
    page = browser.new_page(locale="en-US")
    asset = json.loads((state / "avatar.json").read_text())
    response = page.goto(origin + asset["path"])
    assert response.ok and hashlib.sha256(response.body()).hexdigest() == asset["sha256"]
    page.goto((state / "invite").read_text())
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    expect(page.get_by_text(voter, exact=True).first).to_be_visible()


def sign_in(browser):
    page = browser.new_page(locale="en-US")
    page.goto(origin + "/login")
    page.get_by_placeholder("jessie.smith@example.com").fill(mailbox)
    page.get_by_role("button", name="Continue with email").click()
    expect(page.get_by_role("heading", name="Verify your email")).to_be_visible(timeout=90000)
    mailpit = "http://127.0.0.1:18825/api/v1"
    for _ in range(60):
        with urlopen(mailpit + "/messages", timeout=5) as response:
            messages = json.load(response)["messages"]
        message = next((msg for msg in messages if any(to["Address"] == mailbox for to in msg["To"])), None)
        if message:
            break
        time.sleep(1)
    else:
        raise AssertionError("The local SMTP relay received no sign-in code")
    with urlopen(mailpit + "/message/" + message["ID"], timeout=5) as response:
        body = json.load(response)
    code = re.search(r"\b\d{6}\b", body["Text"])
    assert code, "The email did not contain a six-digit code"
    page.get_by_label("Enter your 6-digit code").fill(code[0])
    page.get_by_role("heading", name="Set up your account").wait_for()
    page.get_by_placeholder("Jessie Smith").fill("Meeting Organizer")
    page.get_by_role("button", name="Continue", exact=True).click()
    page.wait_for_url(lambda url: "/setup" not in url)
    page.goto(origin + "/control-panel")
    page.get_by_role("button", name="Make me an admin").click()
    page.wait_for_url(re.compile(r"/control-panel(?:[/?#]|$)"))
    page.reload()
    expect(page.get_by_role("link", name="Users", exact=True).first).to_be_visible()
    return page


def welcome(browser):
    page = browser.new_page(locale="en-US")
    page.goto(origin)
    expect(page.get_by_role("button", name="Continue with email")).to_be_visible()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"), args=["--no-sandbox"])
    {"welcome": welcome, "create": create, "reopen": reopen}[sys.argv[1]](browser)
    browser.close()
