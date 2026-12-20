"""Check the real proxy, form login, lists, public media and a local-only SMTP sink."""
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


domain, phase, directory = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18521"
owner, admin = sys.stdin.read().splitlines()
fixture = Path(directory)
name = "Field notes"
headers = {"Origin": origin}


def checked(response):
    assert response.ok, (urlsplit(response.url).path, response.status)
    return response.json()["data"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    public = pw.request.new_context(base_url=origin)
    for route in ["/admin", "/admin/login", "/api/settings", "/api/subscribers", "/api/lists"]:
        assert public.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/settings", max_redirects=0).status in (401, 403)
    page = context.new_page()
    page.goto("/admin", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    assert not page.locator("#password2").count()
    page.fill("#username", "admin")
    page.fill("#password", admin)
    page.locator('form[action="/admin/login"] button[type=submit]').click()
    page.locator("article[data-cy=lists]").wait_for()
    settings = checked(api.get("/api/settings"))
    assert settings["app.root_url"] == origin
    assert settings["smtp"][0]["host"] == "smtp.example.invalid"
    print("Verified HTTPS login, access controls and initial settings after", phase)

    page.goto("/admin/lists")
    if phase == "install":
        page.locator('[data-cy="btn-new"]').click()
        page.locator('.modal input[name="name"]').fill(name)
        page.locator('.modal select[name="type"]').select_option("public")
        page.locator('.modal select[name="optin"]').select_option("double")
        page.locator('[data-cy="btn-save"]').click()
        page.locator(".modal-card").wait_for(state="hidden")
        logo = public.get("/public/static/favicon.png")
        assert logo.ok and logo.body().startswith(b"\x89PNG")
        media = checked(api.post("/api/media", headers=headers, multipart={
            "file": {"name": "banner.png", "mimeType": "image/png", "buffer": logo.body()}}))
        assert media["url"] == origin + "/uploads/banner.png"
        (fixture / "banner.png").write_bytes(logo.body())
    page.get_by_text(name, exact=True).first.wait_for()
    lists = checked(api.get("/api/lists"))["results"]
    entry, = [item for item in lists if item["name"] == name]
    assert entry["optin"] == "double" and entry["type"] == "public"
    form = public.get("/subscription/form", max_redirects=0)
    assert form.ok and name in form.text() and "Default list" not in form.text()
    assert public.get("/uploads/banner.png").body() == (fixture / "banner.png").read_bytes()
    print("Verified double opt-in list, anonymous form and uploaded image after", phase)
    if phase == "restart":
        checked(api.post("/api/settings/smtp/test", headers=headers, data={
            "email": "reader@example.org", "host": "listmonk-mail", "port": 1025,
            "auth_protocol": "none", "tls_type": "none", "enabled": True}))
    public.dispose()
    browser.close()
