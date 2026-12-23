"""Use only synthetic data on a disposable umbrelOS host."""

import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from urllib.parse import urlparse
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28429"
owner, initial, changed = [sys.stdin.readline().strip() for _ in range(3)]
email = "owner@wygiwyh.invalid"
updated = "runner@example.invalid"
title = "Market groceries"
receipt = b"Market groceries 24.65 GBP"
expect.set_options(timeout=30000)


def enter(page, api):
    for path in ("/", "/login/", "/api/transactions/", "/export/"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open WYGIWYH", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def verify(page, api):
    assert api.get("/api/transactions/").status in (401, 403)
    login = email if phase == "install" else updated
    page.locator("input[name=username]").fill(login)
    page.locator("input[name=password]").fill(initial if phase == "install" else changed)
    page.locator('form [type="submit"]').first.click()
    page.wait_for_url(origin + "/monthly/**")
    cookies = {c["name"]: c for c in page.context.cookies()}
    session = cookies["__Host-wygiwyh-session"]
    csrf = cookies["__Host-wygiwyh-csrf"]
    assert session["secure"] and session["httpOnly"] and csrf["secure"]
    headers = {"Origin": origin, "X-CSRFToken": csrf["value"], "HX-Request": "true"}
    print(phase, "verified owner sign-in and secure cookies")

    def get(path):
        result = api.get("/api/" + path + "/")
        assert result.ok, (path, result.status)
        return result.json()["results"]

    def add(path, **fields):
        result = api.post("/api/" + path + "/", data=fields, headers=headers)
        assert result.status == 201, (path, result.status)
        return result.json()["id"]

    if phase == "install":
        assert not get("accounts") and not get("transactions")
        currency = add("currencies", code="GBP", name="British Pound", prefix="£ ")
        bank = add("accounts", name="Checking", currency_id=currency)
        tx = add("transactions", account_id=bank, amount="24.65", type="EX", description=title,
                 date=datetime.now(timezone.utc).date().isoformat())
        response = api.post(f"/transaction/{tx}/attachments/", headers=headers,
                            multipart={"attachments": {"name": "receipt.txt", "mimeType": "text/plain", "buffer": receipt}})
        assert response.ok

    entry, = get("transactions")
    assert entry["description"] == title and Decimal(entry["amount"]) == Decimal("24.65")
    assert entry["account"]["currency"]["code"] == "GBP"
    listing = api.get(f'/transaction/{entry["id"]}/attachments/list/', headers=headers)
    assert listing.ok and "receipt.txt" in listing.text()
    link = re.search(r'href="(/transaction/attachments/[0-9a-f-]+/download/)"', listing.text())
    assert link and api.get(link[1]).body() == receipt
    archive = api.post("/export/form/", headers=headers, form={"transactions": "on", "accounts": "on"})
    assert archive.ok
    with ZipFile(BytesIO(archive.body())) as export:
        assert export.testzip() is None
        assert title.encode() in export.read("transactions.csv")
    print(phase, "verified expense, attachment and CSV export")

    page.set_viewport_size({"width": 393, "height": 852})
    page.goto("/transactions/")
    expect(page.locator("body")).to_contain_text(title)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto("/users/")
    row = page.locator("tr.tag")
    expect(row).to_have_count(1)
    expect(row).to_contain_text(login)
    if phase == "install":
        row.locator("a[hx-get]").click()
        form = page.locator('#generic-offcanvas form[hx-post*="/edit/"]')
        form.locator("input[name=email]").fill(updated)
        form.locator("input[name=new_password1]").fill(changed)
        form.locator("input[name=new_password2]").fill(changed)
        with page.expect_response(lambda r: r.request.method == "POST" and "/edit/" in r.url) as reply:
            form.locator('[type="submit"]').click()
        assert reply.value.status == 204
        print("Changed email and password in the owner profile")
    else:
        print("Verified renamed owner without duplicate accounts after restart")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    verify(page, context.request)
    browser.close()
