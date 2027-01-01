"""End-to-end installation test on an empty Umbrel host in CI."""
import os
import re
import sys
from playwright.sync_api import sync_playwright, expect


def main():
    domain, phase, folder = sys.argv[1:]
    if (os.getenv("GITHUB_ACTIONS") != "true" or phase not in ("install", "restart")
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain)):
        raise SystemExit(2)
    os.umask(0o077)
    owner = sys.stdin.readline().strip()
    initial = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":8517"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        for path in ("/", "/api/state", "/bundle.js"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        page.locator(".unlock").wait_for()
        assert page.evaluate("document.fonts.ready.then(() => document.fonts.check('15px Inter'))")
        headers={"X-Sentinel":"1", "Content-Type":"application/json"}
        assert api.post(origin + "/api/state", data={}, headers=headers).status == 401
        page.locator("input[name=password]").fill(initial)
        page.get_by_role("button", name="Unlock", exact=True).click()
        expect(page.get_by_role("heading",name="Pair your Dojo")).to_be_visible()
        page.locator("textarea[name=code]").fill('{"pairing":{"type":"dojo.api","apikey":"invalid","url":"http://127.0.0.1/v2"}}')
        page.get_by_role("button",name="Pair Dojo",exact=True).click()
        expect(page.locator(".error")).to_contain_text("Tor v3")
        page.get_by_role("button",name="Lock wallet").first.click()
        expect(page.locator(".unlock")).to_be_visible()
        res=api.post(origin+"/api/login",data={"password":initial},headers=headers)
        assert res.ok
        headers["X-Session"]=res.json()["token"]
        if phase=="install":
            assert api.post(origin+"/api/disconnect",data={},headers=headers).ok
        res=api.post(origin+"/api/state",data={},headers=headers)
        assert res.ok and res.json()["wallets"]==[]
        assert api.post(origin+"/api/lock",data={},headers=headers).ok
        assert api.post(origin+"/api/state",data={},headers=headers).status==401
        print("Verified HTTPS login, app lock and onion-only pairing during",phase)
        browser.close()


if __name__ == "__main__":
    main()
