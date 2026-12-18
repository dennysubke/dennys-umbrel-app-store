"""Use independent Chromium contexts for an Umbrel owner and a site visitor."""
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

domain, phase, folder = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
first = phase == "install"
origin = f"https://{domain}:18494"
dashboard = f"https://{domain}"
saved = Path(folder) / "site.json"
email = "owner@example.org"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    guest = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for url in ["/", "/signup", "/api/auth/get-session", "/api/sites/1/overview", "/api/admin/sites"]:
        assert guest.request.get(url, max_redirects=0).status in (302, 303, 307, 401, 403), url
    assert guest.request.get("/api/site/unknown", max_redirects=0).status == 404
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/health").text() == "OK"
    assert api.get("/api/version").json()["version"] == "2.10.0"
    assert api.get("/api/config").json()["disableSignup"] == (not first)
    print("Verified HTTPS, dashboard isolation, version and signup setting")
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/signup" if first else "/login", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    action = "sign-up" if first else "sign-in"
    with page.expect_response(f"**/api/auth/{action}/email") as auth:
        page.locator("form button[type=submit]").click()
    assert auth.value.ok, auth.value.status
    if first:
        page.locator("#domain").fill("example.org")
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  re.search(r"/api/organizations/[^/]+/sites$", r.url)) as created:
            page.locator("form button[type=submit]").click()
        assert created.value.status == 201, created.value.status
        site = created.value.json()
        saved.write_text(json.dumps(site))
        page.wait_for_url(re.compile(r"/" + str(site["siteId"]) + r"(/|\?|$)"))
        # Headless browsers are correctly classified as automation. Store this test visit.
        configured = api.put(f'/api/sites/{site["siteId"]}/config', headers={"Origin": origin},
                             data={"blockBots": False, "trackInitialPageView": True})
        assert configured.ok, configured.status
    else:
        site = json.loads(saved.read_text())
        page.wait_for_url(origin + "/")
        existing = api.get(f'/api/organizations/{site["organizationId"]}/sites')
        assert existing.ok and any(s["siteId"] == site["siteId"] for s in existing.json()["sites"])
        closed = api.post("/api/auth/sign-up/email", headers={"Origin": origin},
                          data={"name": "Second", "email": "second@example.org", "password": password})
        assert 400 <= closed.status < 500, closed.status
    assert api.get("/api/auth/get-session").json()["user"]["role"] == "admin"
    print("Verified the owner account and site through the Rybbit interface")
    key = site["id"]
    script = f"{origin}/api/script.js?siteId={key}"
    assert "javascript" in guest.request.get(script).headers["content-type"]
    assert guest.request.get(f"/api/site/tracking-config/{key}").json()["trackInitialPageView"]
    if first:
        # A document on a different origin, with no Umbrel session or Rybbit cookies.
        visitor = guest.new_page()
        test_url = dashboard + "/rybbit-test"
        visitor.route(test_url, lambda route: route.fulfill(
            content_type="text/html", body=f'<title>Visitor test</title><script src="{script}" defer></script>'))
        with visitor.expect_response(lambda r: r.url == origin + "/api/track" and
                                     r.request.method == "POST", timeout=35000) as event:
            visitor.goto(test_url)
        assert event.value.ok and event.value.json()["success"]
        print("Anonymous tracking script recorded a cross-origin pageview")
    browser.close()
