"""Use the Umbrel login and app password, then run a playbook from code-server."""
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from playwright.sync_api import expect, sync_playwright

dashboard = "https://" + sys.argv[1]
origin = dashboard + ":18622"
owner, password = sys.stdin.read().splitlines()
shots = Path(os.environ["RUNNER_TEMP"]) / "ansible-views"
shots.mkdir(exist_ok=True)
expect.set_options(timeout=60000)


def trust_sample():
    # VS Code may defer this prompt until the terminal is opened.
    trust = page.get_by_role("button", name=re.compile(r"trust (the authors|folder|this folder)", re.I))
    if trust.count() and trust.first.is_visible():
        trust.first.click()
        page.wait_for_timeout(1200)


def capture(name):
    page.mouse.move(8, 8)
    page.wait_for_timeout(1200)
    page.screenshot(path=shots / (name + ".png"))


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, color_scheme="dark", locale="en-US",
                                  viewport={"width": 1260, "height": 600}, device_scale_factor=1.5)
    client = context.request
    assert client.get("/login", max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403)
    assert client.post(dashboard + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator("input[type=password]")).to_be_visible()
    page.locator("input[type=password]").fill(password)
    page.locator("input[type=submit]").click()
    expect(page.locator(".monaco-workbench")).to_be_visible()
    explorer = page.locator(".explorer-viewlet")
    expect(explorer.get_by_text("site.yml", exact=True).first).to_be_visible()
    print("Verified local HTTPS, both logins and editor connection")
    page.wait_for_timeout(4500)
    trust_sample()
    explorer.get_by_text("site.yml", exact=True).first.dblclick()
    expect(page.locator(".view-lines").filter(has_text="ansible.builtin.assert").first).to_be_visible()
    page.keyboard.press("Control+Backquote")
    for _ in range(40):
        trust_sample()
        if page.locator(".xterm textarea").count() and not page.locator(".monaco-dialog-box").count():
            break
        page.wait_for_timeout(500)
    trust_sample()
    terminal = page.locator(".xterm textarea").first
    terminal.wait_for(state="attached")
    page.wait_for_timeout(2000)
    trust_sample()
    # Give the recap enough room to show every counter in the terminal.
    page.set_viewport_size({"width": 1640, "height": 780})
    maximize = page.locator('[aria-label^="Maximize Panel"]:visible')
    if maximize.count():
        maximize.first.click()
    page.wait_for_timeout(1200)
    terminal.focus()
    page.keyboard.type("ansible-playbook site.yml", delay=35)
    page.keyboard.press("Enter")
    for _ in range(40):
        result = subprocess.run(["docker", "exec", "ansible-host", "docker", "exec", "denny-ansible_web_1",
                                 "test", "-s", "/home/coder/Ansible/SERVICES.md"])
        if result.returncode == 0:
            break
        time.sleep(1)
    else:
        capture("terminal-error")
        raise AssertionError("Playbook did not produce SERVICES.md from the browser terminal")
    capture("playbook")
    print("Verified a real ansible-playbook run in the browser terminal")
    page.keyboard.press("Control+Backquote")
    page.set_viewport_size({"width": 1260, "height": 600})
    expect(explorer.get_by_text("SERVICES.md", exact=True).first).to_be_visible()
    capture("site")
    explorer.get_by_text("inventory.yml", exact=True).first.dblclick()
    expect(page.locator(".view-lines").filter(has_text="cloud.home.arpa").first).to_be_visible()
    capture("inventory")
    page.keyboard.press("Control+Shift+p")
    picker = page.locator(".quick-input-widget input:visible").first
    picker.fill(">Tasks: Run Task")
    # The fuzzy search can rank "Rerun All Running Tasks" above the exact command.
    command = page.locator(".quick-input-widget .monaco-list-row").filter(
        has_text=re.compile(r"Tasks:\s*Run Task\b"))
    command.first.click()
    capture("tasks")
    for label in ["Check syntax", "Preview changes", "Build local directory"]:
        expect(page.locator(".quick-input-widget")).to_contain_text(label)
    print("Verified the three Ansible tasks are available in the workspace")
    page.keyboard.press("Escape")
    browser.close()
