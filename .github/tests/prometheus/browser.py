"""Exercise the UI and API through the actual Umbrel ingress and login."""
from pathlib import Path
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18623"
sample = Path(fixture) / "sample"
expect.set_options(timeout=30000)


def data(path, **params):
    response = client.get("/api/v1/" + path, params=params)
    assert response.ok, (path, response.status)
    return response.json()["data"]


def wait_value(expression):
    for _ in range(55):
        result = data("query", query=expression)["result"]
        if len(result) == 1 and result[0]["value"][1] == "1":
            return result[0]["value"][0]
        time.sleep(2)
    raise AssertionError((expression, result))


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for scheme in ("http", "https"):
        for route in ["/query", "/metrics", "/api/v1/targets", "/api/v1/query?query=up"]:
            response = client.get(f"{scheme}://{domain}:18623{route}", max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308, 401, 403), route
    assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": base}).ok
    assert data("status/buildinfo")["version"] == "3.17.0"
    assert data("status/runtimeinfo")["storageRetention"] == "15d or 5GiB"
    flags = data("status/flags")
    for key in ["web.enable-lifecycle", "web.enable-admin-api", "web.enable-remote-write-receiver"]:
        assert flags[key] == "false"
    wait_value('up{job="prometheus"}')
    assert data("alertmanagers")["activeAlertmanagers"] == []

    if stage in ("initial", "disconnected"):
        assert [x["labels"]["job"] for x in data("targets")["activeTargets"]] == ["prometheus"]
        assert [g["name"] for g in data("rules")["groups"]] == ["Service health"]
    else:
        wait_value("lab:exporters:up")
        instant = wait_value('up{job="exporters",site="lab"}')
        if stage == "connected":
            sample.write_text(str(instant))
    if stage in ("restart", "disconnected"):
        result = data("query", query='up{site="lab"}', time=sample.read_text())["result"]
        assert len(result) == 1 and result[0]["value"][1] == "1"
        print("Recovered a sample from before restart")

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    editor = page.locator('.cm-content[contenteditable="true"]').first
    editor.click()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.keyboard.type("up")
    page.get_by_role("button", name="Execute", exact=True).click()
    expect(page.locator("body")).to_contain_text('job="prometheus"')
    page.goto("/targets", wait_until="domcontentloaded")
    expect(page.get_by_text(re.compile("^up$", re.I)).first).to_be_visible()
    if stage in ("connected", "restart"):
        expect(page.locator("body")).to_contain_text('site="lab"')
    page.goto("/alerts", wait_until="domcontentloaded")
    page.get_by_text("TargetDown", exact=True).first.click()
    expect(page.locator("body")).to_contain_text("Scrapes have failed for two minutes")
    expect(page.get_by_text("SlowScrape", exact=True).first).to_be_visible()
    print("Verified Umbrel login, PromQL, target health and alerts", stage)
    browser.close()
