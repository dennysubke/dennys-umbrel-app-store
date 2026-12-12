"""Exercise a fresh Norish household through a disposable Umbrel HTTPS origin."""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["NORISH_ORIGIN"]
dashboard = os.environ["NORISH_DASHBOARD"]
install = sys.argv[1] == "install"
recipe_id = Path(os.environ["RUNNER_TEMP"]) / "norish-recipe-id"
title = "Rosemary potatoes"
email = "cook@norish.test"
password = "only-for-this-disposable-kitchen"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    client = context.request
    for path in ("/", "/signup", "/api/auth/get-session"):
        assert client.get(origin + path, max_redirects=0).status == 302
    assert client.post(dashboard + "/trpc/user.login",
                       data={"password": "disposable-norish-host"},
                       headers={"Origin": dashboard}).ok

    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto(origin + "/")
    signup = page.get_by_role("link", name="Sign up", exact=True)
    if install:
        signup.click()
        page.get_by_placeholder("Your name").fill("Alex")
        page.get_by_placeholder("you@example.com").fill(email)
        page.get_by_placeholder("Create a password").fill(password)
        page.get_by_placeholder("Confirm your password").fill(password)
        page.get_by_role("button", name="Create account", exact=True).click()
    else:
        page.get_by_placeholder("you@example.com").fill(email)
        expect(signup).to_have_count(0)
        page.get_by_placeholder("Enter your password").fill(password)
        page.get_by_role("button", name="Sign in", exact=True).click()

    expect(page.get_by_role("button", name="Open user menu")).to_be_visible(timeout=30000)
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    result = client.get(origin + "/api/trpc/admin.getPageRenderers")
    assert result.ok, result.status
    renderers = result.json()["result"]["data"]["json"]
    assert renderers["obscura"]["enabled"] and not renderers["allowPrivateAddresses"]

    def save(procedure, payload):
        response = client.post(origin + "/api/trpc/" + procedure, data={"json": payload},
                               headers={"Origin": origin})
        assert response.ok, (procedure, response.status)
        return response.json()["result"]["data"]["json"]

    if install:
        rid = save("recipes.create", {
            "name": title, "systemUsed": "metric", "servings": 2,
            "recipeIngredients": [{"ingredientName": name, "ingredientId": None,
                                   "amount": None, "unit": None, "order": pos}
                                  for pos, name in enumerate(["potatoes", "rosemary"])],
            "steps": [], "tags": [], "cuisines": [], "categories": [], "images": [], "videos": []
        })
        recipe_id.write_text(rid)
    page.goto(origin + "/recipes/" + recipe_id.read_text())
    expect(page.get_by_role("heading", name=title)).to_be_visible(timeout=30000)

    with page.expect_websocket(predicate=lambda ws: ws.url.endswith("/trpc")) as opened:
        page.goto(origin + "/groceries")
    expect(page.get_by_role("button", name="Add Item")).to_be_visible(timeout=30000)
    assert not opened.value.is_closed()
    if install:
        save("groceries.create", [{"name": "rosemary", "amount": 1, "unit": None}])
    expect(page.locator('[data-grocery-name="rosemary"]').first).to_be_visible(timeout=30000)
    print("Verified Norish account, recipe and shared grocery list on", sys.argv[1])
    browser.close()
