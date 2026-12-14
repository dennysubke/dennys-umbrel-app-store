"""Exercise group links, an even split and reimbursement through the app proxy."""
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
local = domain == "localhost"
dashboard = f"https://{domain}"
origin = "http://127.0.0.1:41873" if local else dashboard + ":18273"
saved = Path(folder) / "group"
expenses = re.compile(r"/groups/[^/]+/expenses(\?|$)")
expect.set_options(timeout=30000)


def create_group(page, title, names):
    page.goto("/groups/create")
    # The active user selector is mounted only after hydration.
    expect(page.get_by_role("combobox").nth(1)).to_be_visible()
    page.locator('input[name="name"]').fill(title)
    for i, name in enumerate(names):
        if i >= 3:
            page.get_by_role("button", name="Add participant").click()
        page.locator(f'input[name="participants.{i}.name"]').fill(name)
    page.get_by_role("button", name="Create", exact=True).click()
    page.wait_for_url(expenses)
    expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
    return page.url.split("/groups/")[1].split("/")[0]


def expense(page, group, title, amount, payer):
    page.goto(f"/groups/{group}/expenses/create")
    submit = page.get_by_role("button", name="Create", exact=True)
    expect(submit).to_be_visible()
    page.locator('input[name="title"]').fill(title)
    page.locator('input[name="amount"]').fill(amount)
    page.get_by_test_id("paid-by").click()
    page.get_by_role("option", name=payer, exact=True).click()
    submit.click()
    page.wait_for_url(expenses)
    expect(page.get_by_test_id("expense-card").filter(has_text=title)).to_be_visible()


def check(page, client):
    if phase == "install":
        group = create_group(page, "City break", ["Lea", "Alex", "Sam"])
        saved.write_text(group)
        expense(page, group, "Dinner", "90", "Lea")
        expense(page, group, "Train", "30", "Alex")

    group_path = "/groups/" + saved.read_text()
    page.goto(group_path + "/expenses")
    expect(page.get_by_test_id("expense-card")).to_have_count(2)
    if phase == "restart":
        # A new browser must pick its participant before sharing the group.
        dialog = page.get_by_role("dialog", name="Who are you?")
        dialog.get_by_role("radio", name="Sam").click()
        dialog.get_by_role("button", name="Save changes").click()
    page.get_by_title("Share", exact=True).click()
    expect(page.locator("input[readonly]")).to_have_value(origin + group_path + "/expenses?ref=share")
    page.keyboard.press("Escape")
    data = client.get(group_path + "/expenses/export/json").json()
    assert data["currencyCode"] == "EUR" and len(data["participants"]) == 3
    assert {e["title"]: e["amount"] for e in data["expenses"]} == {"Dinner": 9000, "Train": 3000}
    assert "Dinner" in client.get(group_path + "/expenses/export/csv").text()
    page.goto(group_path + "/balances")
    for name, value in [("Lea", "€50.00"), ("Alex", "-€10.00"), ("Sam", "-€40.00")]:
        expect(page.locator(f'[data-testid="balance-row"][data-participant="{name}"]')).to_contain_text(value)
    row = page.locator('[data-testid="reimbursement-row"][data-from="Sam"][data-to="Lea"]')
    expect(row).to_contain_text("€40.00")
    if phase == "restart":
        row.get_by_role("link", name="Mark as paid").click()
        expect(page.locator('input[name="title"]')).to_have_value("Reimbursement")
        page.get_by_role("button", name="Create", exact=True).click()
        page.wait_for_url(expenses)
        page.goto(group_path + "/balances")
        expect(page.locator('[data-testid="balance-row"][data-participant="Sam"]')).to_contain_text("€0.00")
        expect(page.get_by_test_id("reimbursement-row")).to_have_count(1)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
        context = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
        client = context.request
        if not local:
            protected = ["/", "/api/health/readiness"]
            if phase == "restart":
                protected.append(f"/groups/{saved.read_text()}/expenses/export/json")
            for path in protected:
                assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
            assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                               headers={"Origin": dashboard}).ok
        assert client.get("/api/health/readiness").json()["services"]["database"]["status"] == "healthy"
        assert client.get("/api/cron/purge-deleted-groups").status == 401
        assert client.get("/manifest.webmanifest").json()["name"] == "Spliit"
        page = context.new_page()
        check(page, client)
        logo = page.locator("header img").first
        expect(logo).to_be_visible()
        assert logo.evaluate("img => img.complete && img.naturalWidth > 0 && img.height <= 64")
        browser.close()
        print(f"Verified Spliit group and balances after {phase}")
