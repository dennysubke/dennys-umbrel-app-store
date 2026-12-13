"""Exercise the browser, embedded data source and an alert without external delivery."""
import json
import sys
import time

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:17000"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "disposable-pass-changed-in-nightingale"
name = "Nightingale collector test"
prefix = "/api/n9e/"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    api = context.request
    for path in ("/", "/metrics", "/api/n9e/datasource/brief"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-nightingale-host"},
                    headers={"Origin": dashboard}).ok
    assert api.get(prefix + "datasource/brief").status == 401
    assert api.get("/prometheus/api/v1/query?query=up").status == 403
    assert api.get(prefix + "version").text().startswith("v9.4.0-")
    page = context.new_page()
    page.goto("/")
    page.locator("#username").fill("root")
    page.locator("#password").fill(initial if install else changed)
    page.locator("#password").press("Enter")
    page.wait_for_url("**/landing", timeout=45000)
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    headers = {"Authorization": "Bearer " + page.evaluate("localStorage.getItem('access_token')"),
               "Origin": origin}

    def call(method, endpoint, data=None):
        response = api.fetch(prefix + endpoint, method=method, headers=headers, data=data)
        assert response.ok, (endpoint, response.status)
        body = response.json()
        assert body["err"] == "", endpoint
        return body.get("dat")

    def get(path):
        return call("GET", path)

    def rejected(secret):
        response = api.post(prefix + "auth/login", data={"username": "root", "password": secret},
                            headers={"Origin": origin})
        assert response.json().get("err") and "dat" not in response.json()

    assert get("self/profile")["admin"]
    assert json.loads(get("config?key=site_info"))["site_url"] == origin
    source, = get("datasource/brief")
    assert source["name"] == "embedded-tsdb"
    board = get("board/nightingale-overview")
    panels = json.loads(board["configs"])["panels"]
    assert len(panels) == 8 and all(p["datasourceValue"] == source["id"] for p in panels)
    if install:
        rejected("root.2020")
        rule = {"name": name, "cate": "prometheus", "prod": "metric",
                "datasource_queries": [{"match_type": 0, "op": "in", "values": [source["id"]]}],
                "prom_eval_interval": 15, "prom_for_duration": 0, "notify_version": 1,
                "annotations": {"summary": "Loopback collector is running"},
                "rule_config": {"queries": [{"prom_ql": "go_goroutines > 0", "severity": 3}]},
                "enable_stimes": ["00:00"], "enable_etimes": ["23:59"],
                "enable_days_of_weeks": [[str(i) for i in range(7)]]}
        assert call("POST", "busi-group/1/alert-rules", [rule]) == {name: ""}
    else:
        rejected(initial)
        assert [r["name"] for r in get("busi-group/1/alert-rules")] == [name]

    query = prefix + f"proxy/{source['id']}/api/v1/query"
    for _ in range(48):
        result = api.get(query, params={"query": "go_goroutines"}, headers=headers).json()["data"]["result"]
        if result and float(result[0]["value"][1]) > 0:
            if any(row["rule_name"] == name for row in get("alert-cur-events/list")["list"]):
                break
        time.sleep(2)
    else:
        raise AssertionError("Missing live collector samples or active alert")
    page.goto("/dashboards/nightingale-overview?__from=now-5m&__to=now")
    expect(page.get_by_text("Active series", exact=True).first).to_be_visible(timeout=30000)
    page.goto("/alert-rules")
    expect(page.get_by_text(name, exact=True).first).to_be_visible(timeout=30000)
    if install:
        call("PUT", "self/password", {"oldpass": initial, "newpass": changed})
    browser.close()
    print("Verified HTTPS login, live metrics, dashboard and alert evaluation", sys.argv[2])
