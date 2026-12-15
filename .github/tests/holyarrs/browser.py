"""Check the upstream UI and media APIs through the Umbrel HTTPS gateway."""
import os
from pathlib import Path
import secrets
import sys
from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:6262"
stage = sys.argv[2]
first = stage == "install"
initial = sys.stdin.read().strip()
fixture = Path(os.environ["RUNNER_TEMP"]) / "holyarrs"
if first:
    (fixture / "changed").write_text("Harbour!" + secrets.token_hex(16))
changed = (fixture / "changed").read_text()
folders = {"/downloads/movies": "movie", "/downloads/shows": "show", "/downloads/music": "music"}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    assert client.get("/readyz").ok
    state = client.get("/api/v1/auth/state").json()
    assert not state["needs_setup"] and state.get("setup_open", False) == first
    assert client.get("/api/v1/library-folders").status == 401
    page = context.new_page()
    page.set_default_timeout(25000)
    page.goto("/", wait_until="domcontentloaded")
    page.locator("#name").fill("admin")
    page.locator("#password").fill(initial if first else changed)
    with page.expect_response("**/api/v1/auth/login") as answer:
        page.locator("#password").press("Enter")
    assert answer.value.ok
    assert any(c["name"].startswith("holyarrs_session") and c["secure"] and c["httpOnly"]
               for c in context.cookies())
    me = client.get("/api/v1/auth/me").json()
    assert me["name"] == "admin" and me["role"] == "owner"
    headers = {"Origin": origin, "X-CSRF-Token": me["csrf"]}
    print("Signed in as the provisioned owner through HTTPS", stage)
    if first:
        page.wait_for_url("**/welcome?**")
        assert client.post("/api/v1/library-folders", data={}, headers={"Origin": origin}).status == 403
        for path, kind in folders.items():
            reply = client.post("/api/v1/library-folders", headers=headers,
                                data={"path": path, "kind": kind, "label": kind.title()})
            assert reply.status == 201, (path, reply.status, reply.text()[:150])
            assert reply.json()["health"] == "ok"
        assert client.post("/api/v1/auth/setup/done", headers=headers).ok
    saved = client.get("/api/v1/library-folders").json()["library_folders"]
    assert {row["path"]: row["kind"] for row in saved} == folders
    assert all(row["health"] == "ok" for row in saved)
    print("All three library folders are available", stage)
    if first:
        assert client.post("/api/v1/auth/password", headers=headers,
                           data={"current": initial, "new": changed}).ok
    else:
        anon = pw.request.new_context(base_url=origin)
        assert anon.post("/api/v1/auth/login", headers={"Origin": origin},
                         data={"name": "admin", "password": initial}).status == 401
        anon.dispose()
        print("Password change persisted", stage)
    browser.close()
