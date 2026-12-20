"""Check sign-in, JSON import, OAuth and a password change through Umbrel HTTPS."""
import json
import sys
from playwright.sync_api import sync_playwright, expect

domain, phase = sys.argv[1:]
origin = f"https://{domain}:18526"
install = phase == "install"
initial = sys.stdin.read().strip()
changed = "Local-fixture-umbrella-226481!"
password = initial if install else changed
title = "Walking the headland"
text = "The path follows a stone wall to the lighthouse."
entry = {"title": title, "url": "https://coast.example/guide",
         "content": f"<p>{text}</p>", "tags": ["hiking"], "mimetype": "text/html",
         "is_archived": 0, "is_starred": 0}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    info = client.get("/api/info").json()
    assert info["version"] == "2.6.19" and info["allowed_registration"] is False
    assert client.get("/api/entries.json").status == 401
    page = context.new_page()
    page.goto("/")
    expect(page).to_have_url(origin + "/login")
    assert page.evaluate("window.isSecureContext")
    assert any(c["name"] == "WALLABAGSESSID" and c["secure"] and c["httpOnly"]
               for c in context.cookies())
    page.locator("#username").fill("wallabag")
    page.locator("#password").fill(password)
    page.locator("#password").press("Enter")
    expect(page.locator("#news_menu")).to_be_visible(timeout=20000)
    if install:
        page.goto("/import/wallabag-v2")
        page.locator("#upload_import_file_file").set_input_files({
            "name": "reading.json", "mimeType": "application/json",
            "buffer": json.dumps([entry]).encode()
        })
        page.locator("#upload_import_file_save").click()
        page.locator('form[action^="/star/"] button').first.click()
        page.goto("/developer/client/create")
        page.locator("#client_name").fill("Umbrel test reader")
        page.locator("#client_save").click()

    page.goto("/starred/list")
    expect(page.locator('[data-test="entry"]')).to_have_count(1)
    page.get_by_text(title, exact=True).first.click()
    expect(page.locator("#article article")).to_contain_text(text)
    expect(page.locator("#article .entry-info")).to_contain_text("hiking")
    page.goto("/developer")
    codes = page.locator(".collapsible-body code").all_text_contents()
    assert len(codes) >= 2

    def token(secret):
        return client.post("/oauth/v2/token", form={
            "grant_type": "password", "username": "wallabag", "password": secret,
            "client_id": codes[0], "client_secret": codes[1]
        })

    assert not token("wallabag").ok
    if not install:
        assert not token(initial).ok
    response = token(password)
    assert response.ok, response.status
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    items = client.get("/api/entries.json", headers=headers).json()["_embedded"]["items"]
    assert len(items) == 1 and items[0]["title"] == title and items[0]["is_starred"]
    print("Verified login, article, tags, star and OAuth after", phase)
    if install:
        page.goto("/config")
        page.locator('a[href="#set4"]').click()
        page.locator("#change_passwd_old_password").fill(initial)
        page.locator("#change_passwd_new_password_first").fill(changed)
        page.locator("#change_passwd_new_password_second").fill(changed)
        page.locator("#change_passwd_save").click()
        assert token(changed).ok
        print("Changed the password in Config")
    browser.close()
