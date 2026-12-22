"""Check the real HTTPS gateway, then use an independent calendar reader."""
import sys
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28403"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
username = "calendarowner"
headers = {"Origin": origin}
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    reader = pw.request.new_context(base_url=origin)
    for path in ["/", "/api/auth/username-only/sign-up", "/api/tokens", "/api/ical/feeds", "/api/v1/agent-feedback"]:
        res = reader.get(path, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], path
    assert reader.get("/api/v1/calendars").status == 401
    assert reader.post("/mcp", data={}).status == 401
    assert reader.get("/api/cal/feed_invalid.ics").status == 404
    assert reader.get("/.well-known/oauth-protected-resource").json()["resource"] == origin + "/mcp"
    metadata = reader.get("/.well-known/oauth-authorization-server/api/auth").json()
    assert metadata["token_endpoint"] == origin + "/api/auth/oauth2/token"
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Keeper.sh").click()
        page.wait_for_url(origin + "/**")
    assert urlsplit(page.url).netloc == domain + ":28403"

    def get(path):
        response = client.get("/api/" + path)
        assert response.ok, (path, response.status)
        return response.json()

    assert get("health")["status"] == "ok"
    assert get("auth/capabilities")["credentialMode"] == "username"
    if phase == "install":
        page.goto("/register", wait_until="networkidle")
        page.locator('input[name="username"]').fill(username)
        form = page.locator('form:has(input[name="username"])')
        form.locator('button[type="submit"]').click()
        form.locator('input[name="password"]').fill(password)
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  urlsplit(r.url).path.endswith("/username-only/sign-up")) as result:
            form.locator('button[type="submit"]').click()
        assert result.value.ok, result.value.status
        page.wait_for_url("**/dashboard**")
        res = client.post("/api/ical/feeds", data={"name": "Shared plans"}, headers=headers)
        assert res.status == 201, res.status
        print("Created a local account and saved a feed through Umbrel HTTPS")
    else:
        login = client.post("/api/auth/username-only/sign-in", headers=headers,
                            data={"username": username, "password": password})
        assert login.ok, login.status
    assert get("auth/get-session")["user"]["username"] == username
    assert any(c["secure"] and c["httpOnly"] and "session_token" in c["name"] for c in context.cookies(origin))
    feed = next(f for f in get("ical/feeds") if f["name"] == "Shared plans")
    link = feed["icalUrl"]
    assert link.startswith(origin + "/api/cal/feed_")
    export = reader.get(link)
    assert export.ok and "BEGIN:VCALENDAR" in export.text()
    token = client.post("/api/tokens", headers=headers, data={"name": phase})
    assert token.status == 201
    auth = {"Authorization": "Bearer " + token.json()["token"]}
    if phase == "import":
        res = reader.post("/api/v1/ics", headers=auth,
                          data={"name": "Weekend", "url": "http://127.0.0.1:38404/weekend.ics"})
        assert res.status == 201, res.status
        source = res.json()["id"]
        path = "/api/v1/ical/feeds/" + feed["id"]
        assert reader.put(path + "/calendars", headers=auth, data={"calendarIds": [source]}).ok
        assert reader.patch(path, headers=auth, data={"includeEventName": False, "customEventName": "Busy"}).ok
    calendars = reader.get("/api/v1/calendars", headers=auth)
    assert calendars.ok
    if phase != "install":
        assert any(c["name"] == "Weekend" for c in calendars.json())
        for _ in range(45):
            events = reader.get("/api/v1/events", headers=auth).json()
            if any(e["title"] == "Sunday brunch" for e in events):
                break
            time.sleep(1)
        else:
            raise AssertionError("Imported event is missing")
        content = reader.get(link).text()
        assert "BEGIN:VEVENT" in content and "SUMMARY:Busy" in content and "Sunday brunch" not in content
        print("Verified calendar import, protected title and independent feed access on", phase)
    reader.dispose()
    browser.close()
