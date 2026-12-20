"""Check both web apps through Umbrel. Only the disposable host sees the synthetic car."""
import sys
import time
from playwright.sync_api import sync_playwright, expect

domain, stage = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
dashboard = "https://" + domain
origin = dashboard + ":18527"
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/sign_in", "/settings", "/grafana/api/health", "/grafana/"]:
        assert client.get(route, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403), route
    assert client.post(dashboard + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator(".phx-connected").first).to_be_attached()
    print("Umbrel access controls, local TLS and LiveView verified")

    if stage == "import":
        expect(page.locator("table")).to_contain_text("TeslaFi12024.csv")
        page.locator("#settings_timezone").select_option("Etc/UTC")
        page.locator("#settings button[type=submit]").click()
        expect(page.locator(".mdi-check-bold")).to_be_attached(timeout=90000)
        print("Imported synthetic drive through the browser")
    else:
        expect(page.locator("#tokens_access")).to_be_visible()
        expect(page.locator("#tokens_refresh")).to_be_visible()
        expect(page.locator("body")).not_to_contain_text("No encryption key provided")
        assert page.locator('a[href^="' + origin + '/grafana/d/"]').count() >= 10
        print("Vehicle onboarding and dashboard links verified")

    page.goto("/settings")
    expect(page.locator(".phx-connected").first).to_be_attached()
    expect(page.locator("#global_settings_base_url")).to_have_value(origin)
    expect(page.locator("#global_settings_grafana_url")).to_have_value(origin + "/grafana")
    length = page.locator("#global_settings_unit_of_length")
    if stage == "install":
        length.select_option("mi")
        for _ in range(30):
            if 'selected value="mi"' in client.get("/settings").text():
                break
            time.sleep(0.25)
        page.reload()
    expect(length).to_have_value("mi")
    print("Vehicle settings verified", stage)

    assert client.get("/grafana/api/health").json()["database"] == "ok"
    assert client.get("/grafana/api/user", max_redirects=0).status in (401, 403)
    page.goto("/grafana/login", wait_until="domcontentloaded")
    page.locator('input[name="user"]').fill("admin")
    page.locator('input[name="password"]').fill(password)
    with page.expect_response(lambda r: r.url.endswith("/grafana/login") and r.request.method == "POST") as login:
        page.locator('button[type="submit"]').first.click()
    assert login.value.ok, login.value.status
    assert client.get("/grafana/api/user").json()["login"] == "admin"
    print("Grafana credentials verified", stage)
    result = client.get("/grafana/api/search?type=dash-db")
    assert result.ok and len(result.json()) >= 15
    source = next(s for s in client.get("/grafana/api/datasources").json() if s["type"] in ("postgres", "grafana-postgresql-datasource"))
    q = {"refId": "A", "datasource": {"uid": source["uid"], "type": source["type"]},
         "format": "table", "rawSql": "SELECT count(*)::int AS drives FROM drives"}
    response = client.post("/grafana/api/ds/query", data={"queries": [q], "from": "0", "to": "1800000000000"},
                           headers={"Origin": origin})
    assert response.ok, response.status
    count = response.json()["results"]["A"]["frames"][0]["data"]["values"][0][0]
    assert count == (0 if stage == "install" else 1), count
    print("Provisioned dashboards verified, Grafana saw", count, "drive(s)")
    browser.close()
