"""Exercise the released dashboard with a private regtest node and no wallet."""
import csv
import io
import os
import sys
import time
from playwright.sync_api import expect, sync_playwright

domain, expected, block_hash = sys.argv[1:]
height = int(expected)
local = domain == "localhost"
origin = "http://127.0.0.1:8348" if local else f"https://{domain}:8348"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"], executable_path=os.getenv("TEST_CHROME"))
    ctx = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1280, "height": 800})
    api = ctx.request
    if not local:
        for path in ["/", "/api/health", "/api/status", "/api/settings", "/api/export.csv"]:
            assert api.get(path, max_redirects=0).status == 302, path
        dashboard = f"https://{domain}"
        assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.readline().strip()},
                        headers={"Origin": dashboard}).ok

    assert api.get("/api/health").json()["ok"]
    for _ in range(120):
        status = api.get("/api/status").json()
        if status["phase"] == "live" and status.get("tip") == height:
            break
        time.sleep(2)
    else:
        raise AssertionError((status["phase"], status.get("tip")))
    assert status["network"] == "regtest" and status["platform"] == "umbrel"
    assert api.get(f"/api/block/{height}").json()["hash"] == block_hash
    block = api.get("/api/block/102").json()
    assert block["op_return"] >= 160 and block["spam_bytes"] >= 160
    assert api.get("/api/block/" + block["hash"]).json() == block
    rows = list(csv.DictReader(io.StringIO(api.get("/api/export.csv").text())))
    assert len(rows) == height + 1 and rows[-1]["hash"] == block_hash
    print(f"Verified block {height}, OP_RETURN detection and CSV export")

    settings = {s["name"]: s for s in api.get("/api/settings").json()["settings"]}
    assert settings["rpc_password"]["value"] == "********"
    assert not settings["rpc_url"]["editable"]
    assert settings["speed_profile"]["editable"]
    if height == 102:
        assert settings["speed_profile"]["value"] == "eco"
        data = {"changes": {"speed_profile": "balanced"}}
        assert api.post("/api/settings", data=data).status == 403
        token = api.get("/api/session").json()["csrf"]
        saved = api.post("/api/settings", headers={"Origin": origin, "X-CSRF-Token": token}, data=data)
        assert saved.ok, saved.status
    else:
        assert settings["speed_profile"]["value"] == "balanced"
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    assert page.goto("/").ok
    expect(page).to_have_title("Monetary View")
    for view, label in [("overview", "Your node stores"), ("history", "Spam per month"),
                        ("blocks", "Spam per block"), ("utxo", "How old they are")]:
        page.locator(f'a[data-view="{view}"]').click()
        expect(page.locator("#main")).to_contain_text(label, timeout=15000)
    assert not errors, errors
    print("Verified dashboard, history, block view, UTXO set and scan settings")
    browser.close()
