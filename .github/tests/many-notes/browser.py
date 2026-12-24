"""Install a sample vault on a disposable Umbrel and check it again after restart."""
from io import BytesIO
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def verify_notes(page, password, phase):
    new = phase == "install"
    if new:
        page.get_by_role("link", name="Sign up").click()
        page.locator('input[name=name]').fill("Local writer")
        page.locator('input[name=password_confirmation]').fill(password)
    else:
        page.locator('input[name=email]').wait_for()
        expect(page.get_by_role("link", name="Sign up")).to_have_count(0)
        assert page.request.get("/register").status == 404
    page.locator('input[name=email]').fill("writer@example.org")
    page.locator('input[name=password]').fill(password)
    page.get_by_role("button", name="Register" if new else "Sign in", exact=True).click()
    if new:
        page.wait_for_url("**/admin/settings")
        expect(page.get_by_text("Registration is now disabled")).to_be_visible()
    else:
        page.wait_for_url("**/vaults**")

    page.goto("/vaults")
    expect(page.locator('a[title="Starter Vault"]')).to_be_visible()
    if new:
        buffer = BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("Harbour.md", "# Morning walk\n\nSee [Tides](/Route/Tides.md) #coast\n")
            archive.writestr("Route/Tides.md", "Meet at the pier. #coast\n")
        page.get_by_title("Import vault").click()
        page.locator("#file-upload").set_input_files(
            {"name": "Field notes.zip", "mimeType": "application/zip", "buffer": buffer.getvalue()}
        )
    vault = page.locator('a[title="Field notes"]')
    vault.wait_for()
    path = vault.get_attribute("href")
    vault.click()
    page.locator('div[title="Harbour"]').click()
    editor = page.locator(".tiptap")
    expect(editor).to_contain_text("Morning walk")
    expect(page.locator('button span[title=Tides]')).to_be_visible()
    if new:
        editor.click()
        page.keyboard.press("Control+End")
        with page.expect_response(lambda r: r.request.method == "PATCH" and "/nodes/" in r.url) as saved:
            page.keyboard.press("Enter")
            page.keyboard.insert_text("Bring binoculars")
        assert saved.value.ok
    expect(editor).to_contain_text("Bring binoculars")
    page.locator("#app-header button").nth(1).click()
    page.locator("input[name=search]").fill("binoculars")
    expect(page.locator('button span[title="/Harbour.md"]')).to_be_visible()
    page.keyboard.press("Escape")
    results = page.request.get(path + "/search?search=tag%3Acoast").json()["data"]["files"]
    assert {item["name"] for item in results} == {"Harbour", "Tides"}
    export = page.request.get(path + "/export")
    assert export.ok
    with ZipFile(BytesIO(export.body())) as archive:
        assert b"Bring binoculars" in archive.read("Harbour.md")
        assert b"pier" in archive.read("Route/Tides.md")
    print(f"{phase} - account, vault, links, autosave, text and tag search and ZIP export verified")


def main():
    domain, phase = sys.argv[1:]
    owner, password = (sys.stdin.readline().strip() for _ in range(2))
    assert owner and len(password) >= 16 and password != owner
    base = f"https://{domain}"
    origin = base + ":6683"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
        api = context.request
        for path in ("/", "/login", "/register", "/vaults", "/admin/settings", "/files/1"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(45000)
        live = []

        def check_socket(socket):
            if socket.url.startswith(f"wss://{domain}:6683/ws/app/"):
                socket.on("framereceived", lambda frame: live.append(True) if "subscription_succeeded" in str(frame) else None)

        page.on("websocket", check_socket)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open Many Notes", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_notes(page, password, phase)
        cookies = {c["name"]: c for c in context.cookies()}
        session = cookies["__Host-denny-many-notes"]
        assert session["secure"] and session["httpOnly"] and cookies["XSRF-TOKEN"]["secure"]
        assert live, "No authenticated Reverb subscription over the Umbrel proxy"
        browser.close()


if __name__ == "__main__":
    main()
