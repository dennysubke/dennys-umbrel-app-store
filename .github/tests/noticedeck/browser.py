"""Use independent admin and reader profiles through the Umbrel HTTPS gateway."""
import io
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import zxingcpp
from PIL import Image
from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18952"
owner_password, app_password, deck_password = sys.stdin.read().splitlines()
initial = stage == "install"
notice = "Saturday cleanup starts at the library"
private = "Meet the other volunteers in room seven"
pending = "Join the spring planting day"
expect.set_options(timeout=25000)


def publish(page, deck, title, *, later=False):
    page.goto(f"/admin/decks/{deck}")
    page.locator("#title").fill(title)
    page.locator("#body").fill("Bring a pair of gloves.")
    page.locator('input[value="deck"]').check()
    if later:
        future = datetime.now(timezone.utc) + timedelta(days=2)
        page.locator("#schedule-local").fill(future.strftime("%Y-%m-%dT%H:%M"))
    else:
        page.locator("#pinned").check()
    page.locator("[data-schedule-submit]").click()
    expect(page.locator("#scheduled" if later else "#published")).to_contain_text(title)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    admin = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
    reader = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 390, "height": 844})
    guest = reader.request
    for route in ["/login", "/admin", "/admin/posts", "/admin/push", "/admin/decks/general/flyer.pdf"]:
        res = guest.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    assert admin.request.post(base + "/trpc/user.login", data={"password": owner_password},
                              headers={"Origin": base}).ok
    page = admin.new_page()
    page.goto("/admin")
    expect(page.locator("#setup-code")).to_have_count(0)
    page.locator("#username").fill("NoticeDeck")
    page.locator("#password").fill(app_password)
    page.get_by_role("button", name="Sign in").click()
    expect(page.locator("h1")).to_have_text("Decks")
    assert any(c["name"] == "noticedeck_session" and c["secure"] and c["httpOnly"]
               for c in admin.cookies())
    if initial:
        page.locator(".deck-add-link").click()
        page.locator("#deck-name").fill("Volunteers")
        page.get_by_role("button", name="Create deck").click()
        page.locator('[aria-label="Settings for Volunteers"]').click()
        page.locator("#protect-volunteers").fill(deck_password)
        page.locator('form[action="/admin/decks/volunteers/protection"] button').click()
        expect(page.locator(".is-protected")).to_contain_text("Protected")
        publish(page, "general", notice)
        publish(page, "general", pending, later=True)
        publish(page, "volunteers", private)
        page.goto("/admin/push")
        page.locator("#push-contact").fill("test@example.org")
        page.get_by_role("button", name="Set up and enable").click()
        expect(page.locator(".alert-status")).to_contain_text("Delivery enabled")
    page.goto("/admin/notices/general")
    expect(page.locator("#scheduled")).to_contain_text(pending)
    page.goto("/admin/notices/volunteers")
    secret_path = page.get_by_role("link", name=private, exact=True).get_attribute("href")
    assert secret_path.startswith("/posts/")
    flyer = admin.request.get("/admin/decks/volunteers/flyer.png")
    assert flyer.ok
    qr = zxingcpp.read_barcode(Image.open(io.BytesIO(flyer.body())))
    assert qr and qr.text == origin + "/decks/volunteers", qr.text if qr else "QR not detected"
    assert admin.request.get("/admin/decks/general/flyer.pdf").body().startswith(b"%PDF-")
    print("Signed in, verified scheduling and decoded the QR flyer")

    phone = reader.new_page()
    phone.goto("/")
    expect(phone.locator(".notice-pinned")).to_contain_text(notice)
    expect(phone.locator("body")).not_to_contain_text(pending)
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    rss = guest.get("/rss.xml").body()
    item = ET.fromstring(rss).find("./channel/item")
    assert item.findtext("title") == notice and item.findtext("link").startswith(origin + "/posts/")
    assert private.encode() not in rss and pending.encode() not in rss
    assert guest.get("/decks/volunteers/rss.xml").status == 404
    for route in ["/decks/volunteers", secret_path]:
        phone.goto(route)
        expect(phone.locator("#deck-password")).to_be_visible()
        expect(phone.locator("body")).not_to_contain_text(private)
    phone.locator("#deck-password").fill(deck_password)
    phone.get_by_role("button", name="Unlock deck").click()
    expect(phone.locator("h1")).to_have_text(private)
    assert guest.get("/decks/volunteers/rss.xml").status == 404
    assert guest.get("/manifest.webmanifest").json()["start_url"] == "/"
    assert guest.get("/sw.js").ok and guest.get("/pwa-icons/192.png").ok
    config = guest.get("/push/config").json()
    assert config["enabled"] and config["key"]
    assert guest.post("/push/preferences", data={"owner": "a" * 43},
                      headers={"Origin": origin}).ok
    print("Verified anonymous reading, RSS, protected links, unlocking and push configuration")
    browser.close()
