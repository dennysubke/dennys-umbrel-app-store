"""Sign in through the real LAN gateway and exercise a disposable OpenProject installation."""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:8965"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "Umbrel-Test-Project!4711-Lan"
views = Path(os.environ["RUNNER_TEMP"]) / "openproject" / "views"


def capture_demo(page):
    """Use only the two built-in sample projects on a fresh CI host."""
    views.mkdir(parents=True, exist_ok=True)
    for key, path in [("gantt", "demo-project/gantt"),
                      ("board", "your-scrum-project/boards"),
                      ("tasks", "demo-project/work_packages"),
                      ("overview", "demo-project")]:
        page.goto("/projects/" + path, wait_until="domcontentloaded")
        if key == "board":
            link = page.get_by_role("link", name="Task board", exact=True).first
            if link.count():
                link.click()
        page.wait_for_timeout(3500)
        page.keyboard.press("Escape")
        page.mouse.move(0, 0)
        page.wait_for_timeout(500)
        page.screenshot(path=views / (key + ".png"), animations="disabled")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin,
                                  viewport={"width": 1536, "height": 860}, device_scale_factor=1.5)
    api = context.request
    for path in ("/", "/api/v3/projects", "/hocuspocus"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-openproject-host"},
                    headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/login")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial if install else changed)
    with page.expect_navigation(wait_until="domcontentloaded"):
        page.locator("#password").press("Enter")
    if install:
        print("Checking first-login password change", flush=True)
        form = page.locator("form:has(input[name=new_password])")
        form.locator("input[name=password]").fill(initial)
        form.locator("input[name=new_password]").fill(changed)
        form.locator("input[name=new_password_confirmation]").fill(changed)
        with page.expect_navigation(wait_until="domcontentloaded"):
            form.locator("[type=submit]").first.click()

    me = api.get("/api/v3/users/me")
    assert me.ok and me.json()["login"] == "admin", me.status
    assert api.get("/api/v3/projects/demo-project").ok
    print("Administrator and demo project verified", flush=True)
    assert page.evaluate("""() => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/hocuspocus');
        ws.onopen = () => { resolve(true); ws.close(); };
        ws.onerror = () => resolve(false);
        setTimeout(() => resolve(false), 12000);
    })"""), "WebSocket handshake failed"
    if install:
        if os.uname().machine == "x86_64":
            capture_demo(page)
        page.goto("/projects")
        # OpenProject accepts session writes from the same HTTPS origin.
        # Let Chromium supply Fetch Metadata and the signed-in cookies.
        status = page.evaluate("""async () => {
            const response = await fetch('/api/v3/projects', {
                method: 'POST',
                headers: {'Content-Type': 'application/json',
                          'X-CSRF-Token': document.querySelector('meta[name=csrf-token]').content},
                body: JSON.stringify({name: 'Umbrel persistence test', identifier: 'umbrel-ci', public: false})
            });
            return response.status;
        }""")
        assert status == 201, status
    project = api.get("/api/v3/projects/umbrel-ci")
    assert project.ok and project.json()["name"] == "Umbrel persistence test", project.status
    print("Verified project data on", sys.argv[2])
    browser.close()
