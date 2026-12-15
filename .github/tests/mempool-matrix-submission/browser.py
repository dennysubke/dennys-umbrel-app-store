"""Test the released app with a deterministic local source, including after recreation."""
import os
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

host, phase = sys.argv[1:]
first = phase == "install"
local = host == "localhost"
origin = "http://127.0.0.1:3033" if local else f"https://{host}:3034"
explorer = "https://umbrel.local:3006" if local else f"https://{host}:3006"
password, token = sys.stdin.read().splitlines()
fixture = "http://127.0.0.1:3080/api"
settings = "/api/settings/data-source"
record = Path(os.environ["RUNNER_TEMP"]) / "first-sample.txt"
expect.set_options(timeout=20000)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"], executable_path=os.getenv("TEST_CHROME"))
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1280, "height": 720})
    api = context.request
    if not local:
        for path in ["/", "/api/health", settings, "/api/mempool/history"]:
            assert api.get(path, max_redirects=0).status == 302, path
        dashboard = f"https://{host}"
        assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                        headers={"Origin": dashboard}).ok
    assert api.get("/api/health").json()["status"] == "ok"
    status = api.get(settings).json()
    assert status["tokenRequired"] and not status["canConfigure"] and "configuration" not in status
    assert api.put(settings, data={"baseUrl": fixture}).status == 401
    assert api.post(settings + "/test", data={"baseUrl": fixture}).status == 401
    auth = {"Authorization": "Bearer " + token}
    source = api.get(settings, headers=auth).json()
    assert source["canConfigure"], "App credentials were not accepted through the gateway"
    if first:
        assert source["source"] == "env"
        assert source["configuration"]["baseUrl"] == (fixture if local else "http://10.21.21.26:3006/api")
        body = {"baseUrl": fixture, "label": "Umbrel"}
        assert api.post(settings + "/test", headers=auth, data=body).json()["ok"]
        assert api.put(settings, headers=auth, data=body).json()["ok"]
    else:
        assert source["source"] == "file" and source["label"] == "Umbrel"
        assert source["configuration"]["baseUrl"] == fixture
    print("Verified authentication, source selection and settings access")
    snapshot = api.get("/api/mempool").json()
    assert snapshot["block"]["height"] == 965412 and snapshot["fees"]["fastestFee"] == 14
    tx = snapshot["transactions"][0]["txid"]
    assert api.get("/api/tx/invalid").status == 400
    assert api.get("/api/tx/" + tx).json()["outputs"] == 2
    link = api.get("/explorer/tx/" + tx, max_redirects=0)
    assert link.status in (302, 307, 308) and link.headers["location"] == explorer + "/tx/" + tx
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("/")
    expect(page.locator("canvas")).to_be_visible()
    expect(page.locator("header")).to_contain_text(re.compile("Umbrel.*live", re.I))
    page.get_by_role("button", name="search tx").click()
    page.locator("#transaction-search-dialog input").fill(tx)
    page.locator("#transaction-search-dialog input").press("Enter")
    expect(page.get_by_text(tx, exact=True)).to_be_visible()
    page.locator('a[href="/tx/' + tx + '"]').click()
    expect(page.locator("h1")).to_have_text("mempool.transaction")
    print("Verified canvas, search, transaction breakdown and local explorer link")
    for attempt in range(45):
        points = api.get("/api/mempool/history?range=1h").json()["points"]
        examples = [item["fetchedAt"] for item in points if item["blockHeight"] == 965412]
        if examples:
            break
        time.sleep(2)
    assert examples, "History collector did not write the test sample"
    if first:
        record.write_text(examples[0])
    else:
        assert record.read_text() in examples, "The original sample was lost"
    page.goto("/stats")
    expect(page.locator("h1")).to_have_text("mempool.statistics")
    expect(page.locator('[aria-label="Current mempool metrics"]')).to_contain_text("14 sat/vB")
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto("/")
    page.get_by_role("button", name="settings").click()
    expect(page.locator("#mempool-settings-token")).to_be_visible()
    expect(page.locator("#mempool-source-url")).to_be_disabled()
    page.locator("#mempool-settings-token").fill(token)
    page.get_by_role("button", name=re.compile("desbloquear configurações", re.I)).click()
    expect(page.locator("#mempool-source-url")).to_be_enabled()
    expect(page.locator("#mempool-source-label")).to_have_value("Umbrel")
    assert not errors, errors
    browser.close()
    print("Verified history, statistics and mobile settings after " + phase)
