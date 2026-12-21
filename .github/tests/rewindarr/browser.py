"""Check a fresh browser session through Umbrel's trusted HTTPS endpoint."""
import sys
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28383"
password = sys.stdin.readline().strip()
expect.set_options(timeout=30000)


def test_service(service, fields, expected="success"):
    result = api.post("/api/settings/connection-test", headers={"Origin": origin}, data={
        "service": service,
        "mediaServerType": "jellyfin" if service != "tautulli" else "plex",
        "fields": list(fields.items()),
    })
    assert result.ok, (service, result.status)
    assert result.json()["status"] == expected, (service, result.json().get("message"))


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ["/", "/settings/connection", "/api/health", "/api/settings/connection-test"]:
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    assert api.get("/api/health").json()["status"] == "ok"
    response = api.get("/", max_redirects=0)
    target = "/settings/general" if phase == "restart" else "/settings/connection"
    assert response.status in (301, 302, 303, 307, 308), response.status
    assert urljoin(origin + "/", response.headers["location"]) == origin + target, response.headers["location"]
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page).to_have_url(origin + target)
    if phase == "initial":
        assert api.get("/api/status").json()["version"] == "v5.21.0"
        expect(page.locator("select[name=statisticsSource]")).to_have_value("tautulli")
        page.locator("select[name=statisticsSource]").select_option("tracearr")
        expect(page.locator("[name=tracearrUrl]")).to_be_visible()
    elif phase == "tautulli":
        data = {"statisticsSource": "tautulli", "tautulliUrl": "http://local-media:8181",
                "tautulliApiKey": "tautulli-test"}
        test_service("tautulli", data)
        test_service("tautulli", {**data, "tautulliApiKey": "wrong"}, "error")
    else:
        data = {"statisticsSource": "tracearr", "tracearrUrl": "http://local-media:3000",
                "tracearrApiKey": "tracearr-test", "jellyfinUrl": "http://local-media:8096"}
        test_service("tracearr", data)
        test_service("tracearr", {**data, "tracearrApiKey": "wrong"}, "error")
        test_service("mediaServer", data)
        if phase == "save":
            page.locator("select[name=statisticsSource]").select_option("tracearr")
            page.locator("[name=tracearrUrl]").fill(data["tracearrUrl"])
            page.locator("[name=tracearrApiKey]").fill(data["tracearrApiKey"])
            # The first response identifies the single server as Jellyfin.
            submit = page.locator("form:has(select[name=statisticsSource]) button[type=submit]")
            submit.click()
            expect(page.locator("[name=jellyfinUrl]")).to_be_visible()
            page.locator("[name=jellyfinUrl]").fill(data["jellyfinUrl"])
            submit.click()
            expect(page).to_have_url(origin + "/settings/general")
        expect(page.locator("form").first).to_be_visible()
    print(f"Verified the {phase} step with Umbrel authentication and HTTPS")
    browser.close()
