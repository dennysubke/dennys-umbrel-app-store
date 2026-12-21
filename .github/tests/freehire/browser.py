"""Exercise the local catalogue and a disposable account through Umbrel HTTPS."""
import platform
import secrets
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18958"
password = sys.stdin.readline().strip()
headers = {"Origin": origin}
key = Path(fixture, "account-password")
email = "reader@example.org"


def checked(response):
    assert response.ok, (response.url.split("?")[0], response.status)
    return response.json()["data"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1420, "height": 850})
    client = context.request
    for route in ["/", "/api/v1/jobs/search", "/api/v1/me/resume"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    assert client.get("/health").ok
    jobs = checked(client.get("/api/v1/jobs/search?limit=10"))
    assert jobs and jobs[0]["title"]
    assert checked(client.get("/api/v1/jobs/search?q=engineer&limit=5"))
    print("Verified HTTPS, Umbrel login and live local keyword results")
    if stage == "install" and platform.machine() == "x86_64":
        # Only public catalogue views from the disposable host, before creating an account.
        views = Path(fixture, "views")
        views.mkdir(exist_ok=True)
        context.add_init_script("""localStorage.setItem('hire.support-toast-dismissed','1');
                                   localStorage.setItem('hire.onboarding','seen');""")
        page = context.new_page()
        for name, route in [("jobs", "/jobs"), ("employers", "/companies"), ("skills", "/insights"),
                            ("search", "/jobs?q=engineer"), ("home", "/")]:
            result = page.goto(route, wait_until="domcontentloaded")
            if result.ok:
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(1200)
                page.screenshot(path=views / (name + ".png"))
        page.close()
    if stage == "install":
        key.write_text(secrets.token_hex(18))
    action = "register" if stage == "install" else "login"
    checked(client.post("/api/v1/auth/" + action, headers=headers,
                        data={"email": email, "password": key.read_text()}))
    assert checked(client.get("/api/v1/auth/me"))["email"] == email
    if stage == "install":
        checked(client.put("/api/v1/me/resume", headers=headers, data={
            "text": "Senior software engineer. Experience with Go, PostgreSQL, TypeScript and Docker."
        }))
    meta = checked(client.get("/api/v1/me/resume"))
    assert meta["enabled"] and meta["present"]
    print("Verified local account and private CV storage", stage)
    page = context.new_page()
    assert page.goto("/jobs", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && !window.gtag")
    assert "8.2M+" not in page.title()
    page.get_by_text(jobs[0]["title"], exact=False).first.wait_for(state="visible", timeout=35000)
    print("Rendered a real job from the local database")
    browser.close()
