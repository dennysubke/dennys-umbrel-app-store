"""Check Git and browser clients against a disposable Umbrel LAN installation."""
import base64
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import urllib.request

from playwright.sync_api import sync_playwright, expect

host, mode = sys.argv[1:]
origin = f"https://{host}:8968"
password = sys.stdin.read()
folder = Path(os.environ["RUNNER_TEMP"]) / "gogs"
project = folder / "tidewatch"
slug = "umbrel/tidewatch"
https = f"{origin}/{slug}.git"
ssh = f"ssh://git@{host}:12268/{slug}.git"
ssl_context = ssl.create_default_context(cafile=os.environ["GIT_SSL_CAINFO"])
auth = "Basic " + base64.b64encode(f"umbrel:{password}".encode()).decode()


def api(path, **payload):
    data = json.dumps(payload).encode() if payload else None
    headers = {"Authorization": auth, "Content-Type": "application/json"}
    request = urllib.request.Request(origin + "/api/v1/" + path, data=data, headers=headers)
    with urllib.request.urlopen(request, context=ssl_context, timeout=30) as response:
        assert response.headers.get_content_type() == "application/json", (path, response.status)
        return json.load(response)


def git(*args, cwd=project):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, timeout=60).strip()


def commit(message):
    git("add", ".")
    git("-c", "user.name=umbrel", "-c", "user.email=umbrel@example.invalid",
        "commit", "-qm", message)


if mode == "install":
    token = api("users/umbrel/tokens", name="Git integration test")["sha1"]
    (folder / "token").write_text(token)
else:
    token = (folder / "token").read_text()
    password = (folder / "new-password").read_text()
auth = "token " + token
askpass = folder / "askpass"
askpass.write_text('#!/bin/sh\ncase "$1" in *Username*) echo umbrel ;; *) cat "$RUNNER_TEMP/gogs/token" ;; esac\n')
askpass.chmod(0o700)
os.environ["GIT_ASKPASS"] = str(askpass)
assert api("user")["username"] == "umbrel"
repo = f"repos/{slug}"
if mode == "install":
    api("user/keys", title="Workstation", key=(folder / "id.pub").read_text().strip())
    info = api("user/repos", name="tidewatch", private=True,
               description="A coastal dashboard for tide forecasts and harbor conditions.")
    assert info["private"] and info["clone_url"] == https and info["ssh_url"] == ssh
    project.mkdir()
    git("init", "-q", "--initial-branch=main")
    git("remote", "add", "origin", https)
    (project / "README.md").write_text("# Tidewatch\n\nCheck the next tide at your favorite harbor.\n")
    (project / "LICENSE").write_text("Example project for local integration tests.\n")
    commit("Start a local tide forecast dashboard")
    for path, contents, message in [
        ("data/harbors.json", '["Bremen", "Bremerhaven", "Cuxhaven"]\n', "Add three North Sea stations"),
        ("tests/test_tides.py", "from src.forecast import format_height\n\ndef test_height():\n    assert format_height(3.14) == '3.14 m'\n", "Check the displayed tide height"),
        ("assets/colors.css", ":root { --tide: #29849e; }\n", "Define the coastal color palette"),
        ("src/forecast.py", 'def format_height(meters):\n    return str(meters) + " m"\n', "Show tide heights in meters"),
    ]:
        dest = project / path
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(contents)
        commit(message)
    (project / "src/forecast.py").write_text(
        'def format_height(meters, unit="m"):\n'
        '    if unit == "ft":\n'
        '        return f"{meters * 3.28084:.1f} ft"\n'
        '    return f"{meters:.2f} m"\n')
    commit("Support metric and imperial tide heights")
    git("push", "origin", "main")
    git("clone", "-q", ssh, "ssh-check", cwd=folder)
    assert git("rev-parse", "HEAD", cwd=folder / "ssh-check") == git("rev-parse", "HEAD")
    git("push", ssh, "HEAD:refs/heads/preview")
    for name, color in [("Design", "#7046c8"), ("Feature", "#147d64"),
                        ("Bug", "#dc493a"), ("Documentation", "#2475bb")]:
        api(repo + "/labels", name=name, color=color)
    # Use the stored IDs from SQLite after Gogs inserts a batch of labels.
    labels = {item["name"]: item["id"] for item in api(repo + "/labels")}
    assert len(labels) == 4 and min(labels.values()) > 0
    for title, label in [
        ("Explain how to add a new harbor", "Documentation"),
        ("Show sunrise and sunset on the chart", "Feature"),
        ("Improve contrast in the dark theme", "Design"),
        ("Keep the selected station after a refresh", "Bug"),
        ("Add a seven-day forecast to the overview", "Feature"),
    ]:
        api(repo + "/issues", title=title, labels=[labels[label]], assignee="umbrel")
else:
    for name, remote in [("restored-ssh", ssh), ("restored-https", https)]:
        git("clone", "-q", remote, name, cwd=folder)
        assert git("rev-parse", "HEAD", cwd=folder / name) == git("rev-parse", "HEAD")
        assert "origin/preview" in git("branch", "-r", cwd=folder / name)

assert len(api(repo + "/issues")) == 5
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US",
                                  viewport={"width": 1240, "height": 830}, device_scale_factor=2)
    assert context.request.get("/install").status == 404
    assert context.request.get(f"/{slug}.git/info/refs?service=git-upload-pack",
                               max_redirects=0).status == 401
    page = context.new_page()
    page.goto("/user/sign_up")
    assert page.locator("input[name=password]").count() == 0
    page.goto("/user/login")
    page.locator("#user_name").fill("umbrel")
    page.locator("#password").fill(password)
    page.locator("#password").press("Enter")
    page.wait_for_url(origin + "/")
    assert any(c["name"] == "i_like_gogs" and c["secure"] for c in context.cookies())
    for name, path, check in [
        ("files", "", "README.md"),
        ("issues", "/issues", "Add a seven-day forecast"),
        ("change", "/commit/" + git("rev-parse", "HEAD"), "format_height"),
        ("history", "/commits/main", "Show tide heights in meters"),
    ]:
        assert page.goto(f"/{slug}" + path).ok
        expect(page.locator("body")).to_contain_text(check)
        if name == "issues":
            expect(page.locator(".issue.list li a.ui.label")).to_have_count(5)
        if mode == "install":
            page.evaluate("document.fonts.ready")
            page.screenshot(path=folder / "views" / (name + ".png"), animations="disabled")
    if mode == "install":
        new_password = secrets.token_urlsafe(24)
        page.goto("/user/settings/password")
        page.locator("#old_password").fill(password)
        page.locator("#password").fill(new_password)
        page.locator("#retype").fill(new_password)
        with page.expect_navigation():
            page.locator("#retype").press("Enter")
        (folder / "new-password").write_text(new_password)
    browser.close()
print("Verified Git and browser clients after", mode)
