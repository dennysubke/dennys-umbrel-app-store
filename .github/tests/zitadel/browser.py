"""Use only the disposable local identity provider on this CI runner."""
import sys

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:8966"
install = sys.argv[2] == "install"
changed = "Test-Only!42-Harbor-Workspace"
initial = "Z1!" + sys.stdin.read() if install else changed
project = "Umbrel workspace"


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    discovery = api.get("/.well-known/openid-configuration", headers={
        "X-Zitadel-Public-Host": "invalid.example",
        "X-Zitadel-Instance-Host": "invalid.example",
    }).json()
    assert discovery["issuer"] == origin
    assert discovery["jwks_uri"].startswith(origin + "/")
    assert api.get(discovery["jwks_uri"]).json()["keys"]
    assert api.get("/debug/ready").status == 404
    assert api.post("/management/v1/projects/_search", data={}).status == 401
    print("Verified issuer, signing keys and unauthenticated access", flush=True)

    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/ui/console/", wait_until="domcontentloaded")

    def proceed():
        page.get_by_role("button", name="Continue", exact=True).click()

    page.locator("input[name=loginName]").fill("admin@zitadel.invalid")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert not page.get_by_text("Register", exact=True).count()
    proceed()
    page.locator("input[name=password]").fill(initial)
    proceed()
    if install:
        page.locator("input[name=currentPassword]").fill(initial)
        page.locator("input[name=password]").fill(changed)
        page.locator("input[name=confirmPassword]").fill(changed)
        proceed()

    page.get_by_text("Projects", exact=True).first.click()
    print("Signed in through Login V2", flush=True)
    if install:
        page.get_by_text("Create New Project", exact=True).first.click()
        page.locator("input:visible").first.fill(project)
        page.get_by_text("Continue", exact=True).first.click()
        page.get_by_text("Owned Project", exact=True).first.wait_for()
        page.get_by_text("Projects", exact=True).first.click()
    page.get_by_text(project, exact=True).first.wait_for()
    print("Verified project on", sys.argv[2])
    browser.close()
