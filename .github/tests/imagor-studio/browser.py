"""Check the real editor, both storage locations and fresh sign-in after restart."""
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify(page, first, password, sample):
    expect(page.get_by_label("Username", exact=True)).to_be_visible()
    page.get_by_label("Username", exact=True).fill("photographer")
    page.get_by_label("Password", exact=True).fill(password)
    if first:
        page.get_by_label("Confirm Password", exact=True).fill(password)
    page.get_by_role("button", name="Create Account" if first else "Sign In", exact=True).click()
    expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    print("Signed in to Imagor Studio")
    page.get_by_role("gridcell", name="Folder: Umbrel-Photos").click()
    coast = page.get_by_role("img", name="Coast.png")
    expect(coast).to_be_visible()
    assert coast.evaluate("async image => {await image.decode(); return image.naturalWidth > 0}")
    print("Loaded a preview from Umbrel Files")
    page.goto("/")
    photo = page.get_by_role("img", name="Postcard.png")
    template = page.get_by_role("img", name="Portrait.imagor.json")
    if first:
        page.locator('input[type="file"]').set_input_files({
            "name": "Postcard.png", "mimeType": "image/png", "buffer": sample.read_bytes()})
        expect(photo).to_be_visible()
        page.goto("/")
    expect(photo).to_be_visible()
    photo.click(button="right")
    page.get_by_role("menuitem", name="Edit", exact=True).click()
    preview = page.get_by_role("img", name="Image preview")
    expect(preview).to_be_visible()
    page.wait_for_function("() => document.querySelector('img[alt=\"Image preview\"]')?.naturalWidth === 160")
    page.get_by_role("button", name="90°", exact=True).click()
    page.wait_for_function("""() => {
        const image = document.querySelector('img[alt="Image preview"]')
        return image?.naturalWidth === 80 && image.naturalHeight === 160
    }""")
    print("Rotated a 160 by 80 image and decoded the result")
    if first:
        page.keyboard.press("Control+s")
        page.get_by_role("textbox", name="Template Name").fill("Portrait")
        page.get_by_role("button", name="Save Template", exact=True).click()
        expect(page.get_by_role("dialog", name="Create Template")).to_be_hidden()
        page.wait_for_url("**/Portrait.imagor.json/editor**")
    page.goto("/")
    expect(template).to_be_visible()
    expect(photo).to_be_visible()
    print("Confirmed the gallery lists the source and saved template")
    if not first:
        template.click()
        expect(preview).to_be_visible()
        page.wait_for_function("""() => {
            const image = document.querySelector('img[alt="Image preview"]')
            return image?.naturalWidth === 80 && image.naturalHeight === 160
        }""")
        print("Reopened the template and verified the saved rotation")


def main():
    domain, phase, filename = sys.argv[1:]
    base = f"https://{domain}"
    origin = f"{base}:28415"
    owner, password = [sys.stdin.readline().strip() for _ in range(2)]
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
        context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
        for path in ("/", "/admin-setup", "/api/auth/first-run", "/api/query"):
            response = context.request.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                    headers={"Origin": base}).ok
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open Imagor Studio").click()
            page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        assert context.request.post("/api/auth/guest", data={}).status == 403
        assert context.request.get("/api/auth/first-run").json()["isFirstRun"] == (phase == "install")
        verify(page, phase == "install", password, Path(filename))
        browser.close()


if __name__ == "__main__":
    main()
