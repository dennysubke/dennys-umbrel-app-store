"""Check an invitation and a purchase in two independent browser sessions."""
from pathlib import Path
import re
import secrets
import sys
from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
origin = f"https://{domain}:3280"
password = sys.stdin.read().strip()
first = stage == "install"
credentials = Path(fixture) / "accounts"
if first:
    credentials.write_text(secrets.token_hex(14) + "\n" + secrets.token_hex(14))
changed, guest_password = credentials.read_text().splitlines()
headers = {"Origin": origin, "Accept": "application/json"}
expect.set_options(timeout=20000)


def login(page, username, secret):
    page.goto("/")
    page.locator("#username").fill(username)
    page.locator("#password").fill(secret)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url(origin + "/lists")
    assert any(c["name"] == "wishlist_session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())


def add_wish(page, path):
    image = page.request.get("/favicon-32x32.png")
    assert image.ok and image.body().startswith(b"\x89PNG")
    result = page.request.post(path + "/create-item", headers=headers, multipart={
        "name": "Travel journal", "quantity": "1", "lists": path.split("/")[-1],
        "image": {"name": "cover.png", "mimeType": "image/png", "buffer": image.body()},
        "price": "12.50", "currency": "EUR", "note": "Unlined paper"
    })
    assert result.ok and result.json()["type"] == "redirect"


def invite(owner, friend):
    owner.goto("/admin/groups")
    owner.get_by_role("cell", name="Default", exact=True).click()
    owner.wait_for_url(re.compile(r"/admin/groups/[a-z0-9-]+/members$"))
    result = owner.request.post("/api/users/invite", headers=headers, data={
        "group": owner.url.split("/")[-2], "method": "link"
    })
    assert result.ok
    url = result.json()["url"]
    assert url.startswith(origin + "/signup?token=")
    friend.goto(url)
    friend.locator("#name").fill("Alex")
    friend.locator("#username").fill("alex")
    friend.locator("#email").fill("alex@example.invalid")
    friend.locator("#password").fill(guest_password)
    friend.locator("#confirmpassword").fill(guest_password)
    friend.get_by_role("button", name="Create account").click()
    friend.wait_for_url(origin + "/lists")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    owner, friend = [browser.new_page(base_url=origin, locale="en-US") for _ in range(2)]
    login(owner, "admin", password if first else changed)
    assert friend.request.get("/signup").status == 401
    card = owner.get_by_test_id("list-container").locator("a[href^='/lists/']").first
    expect(card).to_be_visible()
    path = card.get_attribute("href")
    assert friend.request.get(path, max_redirects=0).status in (302, 307)
    if first:
        add_wish(owner, path)
        invite(owner, friend)
        print("Verified private list, image upload and group invitation", flush=True)
    else:
        login(friend, "alex", guest_password)
    friend.goto(path)
    expect(friend.get_by_test_id("name").first).to_have_text("Travel journal")
    image = friend.locator("img[src*='/api/assets/']").first
    expect(image).to_be_visible()
    assert friend.request.get(image.get_attribute("src")).body()[8:12] == b"WEBP"
    if first:
        friend.get_by_role("button", name="Claim", exact=True).click()
        friend.get_by_role("button", name="Unclaim", exact=True).wait_for()
        friend.get_by_role("button", name="Mark item as purchased", exact=True).click()
        friend.get_by_role("button", name="Mark item as not purchased").wait_for()
        result = owner.request.post("/account?/passwordchange", headers=headers,
                                    form={"oldPassword": password, "newPassword": changed})
        assert result.ok and result.json()["type"] == "success"
    friend.goto("/claims")
    expect(friend.get_by_test_id("claims-container")).to_contain_text("Travel journal")
    expect(friend.get_by_role("button", name="Mark item as not purchased")).to_be_visible()
    owner.goto(path)
    expect(owner.get_by_test_id("name").first).to_have_text("Travel journal")
    expect(owner.get_by_test_id("quantity-claimed")).to_have_count(0)
    print("Verified credentials, uploaded photo and purchased gift", stage, flush=True)
    browser.close()
