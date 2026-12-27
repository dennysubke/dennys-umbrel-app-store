"""Verify the two logins and an offline usage import on the disposable Umbrel."""
import os
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def verify(page, phase, tmp, initial):
    expect(page.locator("form.login-form")).to_be_visible()
    api = page.context.request
    assert api.get("/api/settings", max_redirects=0).status == 401
    assert api.get("/metrics", max_redirects=0).status == 401
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial)
    page.locator(".login-button").click()
    expect(page.locator("#settings-btn")).to_be_visible()
    assert any(c["name"] == "onwatch_session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    print("Both logins and session flags verified")

    def snapshot(name):
        if phase != "import" or os.getenv("RUNNER_ARCH") != "X64":
            return
        dest = tmp / "screens"
        dest.mkdir(exist_ok=True)
        page.mouse.move(1, 1)
        page.wait_for_timeout(1200)
        page.screenshot(path=dest / (name + ".png"), animations="disabled")

    usage_url = "/api/api-integrations/current"
    if phase == "install":
        assert api.get(usage_url).json() == {}
    else:
        for _ in range(35):
            data = api.get(usage_url).json()
            if data.get("Research", {}).get("requestCount") == 72:
                break
            time.sleep(1)
        assert len(data) == 3 and all(item["requestCount"] == 72 for item in data.values())
        assert data["Research"]["totalTokens"] > 0 and data["Translations"]["totalCostUsd"] > 0
        print("Verified 216 usage records without duplicates")
        page.goto("/?provider=api-integrations", wait_until="domcontentloaded")
        expect(page.locator("#api-integrations-grid .api-integrations-card")).to_have_count(3)
        snapshot("dashboard")
        page.locator(".chart-section").evaluate("el => el.scrollIntoView({block:'center'})")
        snapshot("usage")

    page.goto("/settings", wait_until="domcontentloaded")
    page.locator('[data-tab="providers"]').click()
    page.locator(".provider-unconfigured summary").click()
    btn = page.locator('.provider-settings-btn[data-provider-key="openrouter"]')
    btn.click()
    expect(page.locator("#ps-openrouter-api_key")).to_be_visible()
    assert page.locator("#ps-openrouter-api_key").input_value() == ""
    snapshot("openrouter")
    page.locator("#provider-settings-cancel").click()
    page.locator('[data-tab="notifications"]').click()
    warning = page.locator("#threshold-warning")
    if phase == "install":
        warning.fill("73")
        with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "PUT") as saved:
            page.locator("#settings-save-btn").click()
        assert saved.value.ok
    else:
        expect(warning).to_have_value("73")
        # Place both threshold controls below the sticky header.
        warning.evaluate("""el => {
            const section = el.closest(".settings-section");
            const bar = document.querySelector(".settings-header");
            window.scrollBy(0, section.getBoundingClientRect().top - bar.offsetHeight - 10);
        }""")
        snapshot("alerts")
    assert api.get("/api/settings").json()["notifications"]["warning_threshold"] == 73
    print("Verified OpenRouter setup form and alert threshold")


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner, initial = sys.stdin.readline().strip(), sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":9211"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US", color_scheme="dark",
                                  viewport={"width": 1200, "height": 570}, device_scale_factor=2)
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
        verify(page, phase, Path(tmp), initial)
        browser.close()


if __name__ == "__main__":
    main()
