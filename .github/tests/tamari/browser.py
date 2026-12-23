"""Check the HTTPS proxy and a synthetic cookbook on a disposable Umbrel host."""

import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28425"
owner, password = [sys.stdin.readline().strip() for _ in range(2)]
email = "kitchen@example.com"
title = "Lemon and herb potatoes"
plan = Path(fixture) / "date"
expect.set_options(timeout=30000)


def enter(page, api):
    for path in ("/", "/login", "/register", "/my-recipes/all", "/recipe-photos/default01.png"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Tamari", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def submit(page, selector):
    with page.expect_navigation(wait_until="load") as nav:
        page.locator(selector).click()
    assert nav.value.ok, nav.value.status


def sign_in(page):
    page.goto("/register")
    if phase == "install":
        for address in ("demo@tamariapp.com", email):
            page.locator("#email").fill(address)
            page.locator("#password").fill(password)
            page.locator("#password2").fill(password)
            submit(page, "#submit")
            if address != email:
                assert urlparse(page.url).path == "/register"
        assert urlparse(page.url).path == "/login"
    else:
        expect(page.locator("body")).to_contain_text("Registration is disabled")
        page.goto("/login")
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    submit(page, "#submit")
    page.wait_for_url("**/my-recipes/all")
    cookie = next(c for c in page.context.cookies() if c["name"] == "__Host-tamari_session")
    assert cookie["secure"] and cookie["httpOnly"]
    print(phase, "verified registration policy, sign-in and HTTPS session")


def cookbook(page, api):
    if phase == "install":
        page.goto("/add-recipe")
        page.locator("#recipe_name").fill(title)
        page.locator("#category").select_option(label="Sides")
        page.locator("#ingredients").fill("500 g potatoes\nFresh thyme\n1 lemon")
        page.locator("#instructions").fill("Cut the potatoes.\nRoast with thyme and lemon.")
        photo = api.get("/recipe-photos/default01.png")
        assert photo.ok and photo.body().startswith(b"\x89PNG")
        page.locator("#image").set_input_files(
            {"name": "potatoes.png", "mimeType": "image/png", "buffer": photo.body()}
        )
        submit(page, "input.manual-btn")
    page.goto("/my-recipes/all")
    card = page.locator("a[data-recipe-id]").filter(has_text=title)
    expect(card.locator("[data-bgimage]")).to_be_visible()
    photo = card.locator("[data-bgimage]").get_attribute("data-bgimage")
    assert photo.startswith(origin + "/recipe-photos/") and "/default" not in photo
    uploaded = api.get(photo)
    assert uploaded.ok and uploaded.headers["content-type"].startswith("image/")
    assert "private" in uploaded.headers["cache-control"]
    path = card.get_attribute("href")
    page.goto(path)
    expect(page.locator("body")).to_contain_text("Fresh thyme")
    if phase == "install":
        page.locator(".btn-addtolist").click()
        page.locator("#selectlist").select_option(label="Miscellaneous")
        submit(page, "#addtolist .btn-submit")
        page.locator('[aria-label="Schedule Recipe"]').click()
        selected = page.locator("#selectdate").select_option(index=2)
        plan.write_text(selected[0])
        submit(page, "#scheduler .btn-submit")
    page.goto("/shopping-lists")
    expect(page.locator("body")).to_contain_text("Fresh thyme")
    page.goto("/meal-planner/calendar/details?date=" + plan.read_text())
    expect(page.locator("body")).to_contain_text(title)
    pdf = api.get(path + "/pdf")
    assert pdf.ok and pdf.body().startswith(b"%PDF-")
    page.goto("/account/preferences")
    expect(page.locator(".flask-moment")).to_have_count(2)
    expect(page.locator(".flask-moment").first).to_be_visible()
    assert "cdnjs.cloudflare.com" not in page.content()
    page.goto("/logout")
    assert api.get(photo).status == 404
    print(phase, "verified recipe, private photo, shopping list, planned meal and PDF")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    sign_in(page)
    cookbook(page, context.request)
    browser.close()
