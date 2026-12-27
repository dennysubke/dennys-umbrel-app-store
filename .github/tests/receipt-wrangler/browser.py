"""Install, populate and reopen a disposable Receipt Wrangler instance on Umbrel."""
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def receipt_image(ctx, today):
    page = ctx.new_page()
    page.set_viewport_size({"width": 480, "height": 482})
    page.set_content("""<style>
        body { margin: 0; background: #fffcf4; color: #242927; padding: 26px 35px; text-align:center;
               font: 19px/1.35 monospace }
        h1 { font: bold 32px Georgia; letter-spacing: 1px; margin: 6px auto 0 }
        div { border-top: 2px dashed #555; padding: 12px 0; margin-top: 10px; text-align:left }
        b { float:right } strong { font-size: 25px; line-height: 1.1 }
        aside { height: 35px; margin: 16px auto 11px; width: 70%;
                background: repeating-linear-gradient(to right,#333 0 3px,transparent 3px 6px,#333 6px 12px,
                transparent 12px 14px,#333 14px 15px,transparent 15px 19px); }
        </style><h1>HARBOR MARKET</h1>Fresh produce &amp; groceries<br>""" + today.isoformat() + """
        <div><b>8.40</b>Farm eggs<br><b>6.25</b>Sourdough loaf<br><b>10.20</b>Fresh berries<br>
        <b>15.00</b>House blend coffee<br><b>8.50</b>Olive oil</div>
        <div><strong><b>$48.35</b>TOTAL</strong></div>
        <aside></aside>Thank you for shopping local!""")
    data = page.screenshot()
    page.close()
    return data


def seed(page, info):
    api = page.context.request
    group = next(g['id'] for g in info["groups"] if not g.get("isAllGroup"))
    uid = info["claims"]["userId"]

    def send(path, method="GET", **kwargs):
        time.sleep(0.16)
        response = api.fetch("/api/" + path, method=method, **kwargs)
        assert response.ok, (path, response.status)
        return response.json()

    def labels(resource, names):
        known = {row["name"]: row for row in info.get(resource+"s", []) or []}
        out = {}
        for name in sorted(set(names)):
            row = known.get(name) or send(resource, "POST", data={"name": name, "description": name})
            out[name] = {"id": row["id"], "name": name}
        return out

    rows = [
        ("Harbor Market", "48.35", "Groceries", "Weekly", "OPEN"),
        ("North Star Rail", "74.50", "Travel", "Weekend", "RESOLVED"),
        ("Birch & Bean", "13.80", "Dining", "Coffee", "RESOLVED"),
        ("Riverside Cycles", "98.00", "Transport", "Repairs", "NEEDS_ATTENTION"),
        ("Oak Street Books", "29.90", "Leisure", "Gifts", "RESOLVED"),
        ("Meadow Farm", "32.75", "Groceries", "Weekly", "OPEN"),
        ("Luna Pizzeria", "43.60", "Dining", "Weekend", "RESOLVED"),
        ("City Tram", "16.00", "Transport", "Weekly", "RESOLVED"),
        ("Alpine Lodge", "149.00", "Travel", "Weekend", "OPEN"),
        ("The Corner Deli", "21.40", "Dining", "Lunch", "RESOLVED"),
        ("Grove Cinema", "24.00", "Leisure", "Weekend", "RESOLVED"),
        ("Market Square", "62.12", "Groceries", "Weekly", "RESOLVED"),
    ]
    cats = labels("category", [row[2] for row in rows])
    tags = labels("tag", [row[3] for row in rows])
    today = datetime.datetime.now(datetime.timezone.utc).date()
    for i in reversed(range(len(rows))):
        name, amount, cat, tag, status = rows[i]
        day = today - datetime.timedelta(days=i)
        data = {"name": name, "amount": amount, "groupId": group, "paidByUserId": uid,
                "date": day.isoformat() + "T00:00:00Z", "status": status,
                "categories": [cats[cat]], "tags": [tags[tag]]}
        if i == 0:
            data["receiptItems"] = [
                {"name": item, "amount": cost, "chargedToUserId": uid, "status": "OPEN"}
                for item, cost in [("Farm eggs", "8.40"), ("Sourdough loaf", "6.25"),
                                   ("Fresh berries", "10.20"), ("House blend coffee", "15.00"),
                                   ("Olive oil", "8.50")]]
        rid = send("receipt", "POST", data=data)["id"]
    picture = receipt_image(page.context, today)
    attachment = send("receiptImage", "POST", multipart={
        "receiptId": str(rid), "file": {"name": "market.png", "mimeType": "image/png", "buffer": picture}})
    dashboards = send(f"dashboard/{group}") or []
    data = {"name": "Spending overview", "groupId": str(group), "widgets": [
        {"name": "Spending by category", "widgetType": "PIE_CHART",
         "configuration": {"chartGrouping": "CATEGORIES", "filter": {}}},
        {"name": "Recent purchases", "widgetType": "FILTERED_RECEIPTS", "configuration": {}},
        {"name": "Spending by tag", "widgetType": "PIE_CHART",
         "configuration": {"chartGrouping": "TAGS", "filter": {}}}]}
    if dashboards:
        send("dashboard/" + str(dashboards[0]["id"]), "PUT", data=data)
    else:
        send("dashboard", "POST", data=data)
    return group, rid, attachment["id"], hashlib.sha256(picture).hexdigest()


def verify(page, phase, tmp, initial, changed):
    api = page.context.request
    page.goto("/auth/login")
    expect(page.get_by_label("Username", exact=True)).to_be_visible()
    if phase == "install":
        r = api.post("/api/login/", data={"username": "admin", "password": "admin"})
        assert not r.ok
    page.get_by_label("Username", exact=True).fill("admin")
    page.get_by_label("Password", exact=True).fill(initial if phase == "install" else changed)
    page.get_by_role("button", name="Login", exact=True).click()
    page.wait_for_url(re.compile(r"/dashboard/group/\d+"))
    print("Signed in through Umbrel and Receipt Wrangler")
    info = api.get("/api/user/appData").json()
    assert info["claims"]["username"] == "admin"
    state = tmp/"fixture.json"
    if phase == "install":
        state.write_text(json.dumps(seed(page, info)))
        print("Saved twelve purchases, a receipt image and a dashboard")
    group, rid, file_id, checksum = json.loads(state.read_text())
    assert api.get(f"/api/receipt/{rid}").json()["name"] == "Harbor Market"
    result = api.get(f"/api/receiptImage/{file_id}/download")
    assert result.ok and hashlib.sha256(result.body()).hexdigest() == checksum
    if phase == "install":
        uid = info["claims"]["userId"]
        assert api.post(f"/api/user/{uid}/resetPassword", data={"password": changed}).ok
        return

    screens = tmp/"screens"
    screens.mkdir(exist_ok=True)

    def capture(name):
        page.mouse.move(0, 0)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1700)
        page.screenshot(path=screens/(name+".png"), animations="disabled")

    page.goto(f"/receipts/group/{group}")
    expect(page.get_by_test_id("receipts-overflow-menu")).to_be_visible()
    expect(page.get_by_text("Harbor Market", exact=True).first).to_be_visible()
    capture("purchases")
    page.goto(f"/receipts/{rid}/view")
    expect(page.locator("app-receipt-form form, form").first).to_be_visible()
    stage = page.get_by_test_id("receipt-image-stage")
    expect(stage).to_be_visible()
    capture("overview")
    page.get_by_text("Details", exact=True).first.evaluate(
        """el => {
            el.scrollIntoView({block: "start", behavior: "instant"});
            for (let a = el.parentElement; a; a = a.parentElement) {
                if (a.scrollTop > 0) { a.scrollTop -= 18; break; }
            }
        }""")
    capture("detail")
    page.goto(f"/dashboard/group/{group}")
    expect(page.locator("app-pie-chart canvas").first).to_be_visible()
    capture("dashboard")
    print("Recorded views at desktop width")
    print("Verified dashboard, list, receipt and original image after restart")


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner, initial, changed = (sys.stdin.readline().strip() for _ in range(3))
    base = "https://" + domain
    origin = base + ":18532"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US", color_scheme="light",
                                  viewport={"width": 1640, "height": 850}, device_scale_factor=2)
        api = ctx.request
        r = api.get("/", max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"]
        assert api.post(base+"/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin+"/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, phase, Path(tmp), initial, changed)
        browser.close()


if __name__ == "__main__":
    main()
