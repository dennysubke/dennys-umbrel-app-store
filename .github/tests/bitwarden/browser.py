"""Fresh Bitwarden account, isolated client requests and a persistent note."""
import secrets
import sys
import uuid
from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright

domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18943"
owner, master = sys.stdin.read().splitlines()
email = "reader@example.org"
note = "Umbrel restart check"
content = "A note saved before the service restarted."
expect.set_options(timeout=60000)


def verify_config(client):
    response = client.get("/api/config", max_redirects=0)
    assert response.ok, response.status
    config = response.json()
    env = config["environment"]
    assert config["version"] == "2026.11.3"
    assert env["vault"] == origin and env["cloudRegion"] == "EU"
    for path in ("api", "identity", "notifications"):
        assert env[path] == origin + "/" + path
    assert config["settings"]["disableUserRegistration"] == (stage == "restart")
    assert client.get("/identity/.well-known/openid-configuration", max_redirects=0).ok
    assert client.get("/api/sync", max_redirects=0).status == 401
    print("Verified HTTPS addresses, registration policy and client routes")


with sync_playwright() as pw:
    guest = pw.request.new_context(base_url=origin)
    for endpoint in ["/", "/admin/login", "/identity/accounts/register/finish",
                     "/identity/accounts/register/send-verification-email"]:
        response = guest.get(endpoint, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308, 401, 403), (endpoint, response.status)
    login = pw.request.new_context(base_url=origin)
    assert login.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, storage_state=login.storage_state())
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin

    def button(name):
        return page.get_by_role("button", name=name, exact=True).first

    def text(name):
        return page.get_by_text(name, exact=True).first

    if stage == "install":
        expect(text("Set up Bitwarden")).to_be_visible()
        assert (guest.get("/api/config", max_redirects=0)).status == 404
        # The isolated server uses throwaway inputs. No account or real
        # installation key is provisioned at bitwarden.com.
        fields = {"installation": str(uuid.uuid4()), "key": secrets.token_hex(18), "region": "EU",
                  "token": page.locator("input[name=token]").input_value()}
        for header, body, status in [
            ("https://example.invalid", fields, 403),
            (origin, {**fields, "token": "invalid"}, 403),
            (origin, {**fields, "installation": str(uuid.UUID(int=0))}, 400),
        ]:
            result = context.request.post("/", form=body, headers={"Origin": header}, max_redirects=0)
            assert result.status == status, result.status
        page.locator("[name=region]").select_option("EU")
        for field in ("installation", "key"):
            page.locator(f"[name={field}]").fill(fields[field])
        button("Start Bitwarden").click()
        expect(page.get_by_role("status")).to_contain_text("Settings saved")
        print("Owner setup accepted. Waiting for the SQLite migrations and web vault.")
        page.locator("#email").wait_for(timeout=420000)
        verify_config(guest)
        text("Create account").click()
        page.locator("#register-start_form_input_email").fill(email)
        button("Continue").click()
        page.locator("#input-password-form_new-password").fill(master)
        page.locator("#input-password-form_new-password-confirm").fill(master)
        page.locator("#input-password-form_check-for-breaches").uncheck()
        button("Create account").click()
    else:
        verify_config(guest)
        page.locator("#email").fill(email)
        button("Continue").click()
        page.locator("#masterPassword").fill(master)
        button("Log in").click()

    # The welcome dialog makes the vault toolbar inaccessible to
    # get_by_role until the user finishes or skips the tour.
    add = page.locator("#newItemDropdown")
    intro = text("Add it later")
    intro.or_(add).or_(button("Skip")).first.wait_for(timeout=100000)
    if intro.is_visible():
        intro.click()
        text("Skip to web app").click()
    add.or_(button("Skip")).first.wait_for()
    try:
        button("Skip").wait_for(timeout=10000)
    except PlaywrightTimeout:
        # Some profiles have already completed the vault tour.
        expect(button("Add")).to_be_visible()
    else:
        button("Skip").click()
    expect(button("Add")).to_be_visible()
    print("Vault toolbar ready after", stage)

    if stage == "install":
        button("Add").click()
        page.get_by_role("menu").get_by_text("Note", exact=True).click()
        page.locator("input[formcontrolname=name]").fill(note)
        page.locator("textarea[formcontrolname=notes]").fill(content)
        button("Save").click()
    else:
        text(note).click()
    expect(page.get_by_role("dialog").locator("textarea")).to_have_value(content)
    expect(text("View note")).to_be_visible()
    print("Verified the note in the web vault after", stage)
    browser.close()
