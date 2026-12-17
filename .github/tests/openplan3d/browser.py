"""Test the production editor and its local library in a fresh browser."""
import json
import sys
from playwright.sync_api import expect, sync_playwright


def exercise(context, origin):
    api = context.request
    for route in ["/api/handoffs", "/api/assistant-shares"]:
        response = api.post(route, data={}, headers={"Origin": origin})
        assert response.status == 503, (route, response.status)
    errors, external = [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if
            r.url.startswith(("http:", "https:")) and not r.url.startswith(origin + "/") else None)
    button = lambda name: page.get_by_role("button", name=name, exact=True)
    page.goto("/", wait_until="networkidle")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.get_by_role("button", name="Use a Template").click()
    page.get_by_role("button", name="Studio Apartment").click()
    editor = page.get_by_label("Floor plan editor canvas", exact=True)
    expect(editor).to_be_visible(timeout=30000)
    name = page.get_by_title("Click to rename", exact=True)
    name.click()
    field = page.get_by_role("textbox", name="Project name", exact=True)
    field.fill("Harbour studio")
    field.press("Enter")
    button("Save").click()
    expect(page.get_by_text("Saved", exact=False).first).to_be_visible()
    page.reload(wait_until="networkidle")
    expect(name).to_have_text("Harbour studio")
    button("File").click()
    with page.expect_download() as download:
        button("Download JSON").click()
    project = json.loads(download.value.path().read_text())
    assert project["name"] == "Harbour studio"
    floor = project["floors"][0]
    assert len(floor["walls"]) == 8 and len(floor["windows"]) == 2 and floor["furniture"]
    page.keyboard.press("Escape")
    button("3D").click()
    viewer = page.get_by_role("region", name="3D floor plan viewer", exact=True)
    expect(viewer.locator("canvas").last).to_have_attribute("data-rendered", "true", timeout=60000)
    page.wait_for_load_state("networkidle")
    page.goto("/", wait_until="networkidle")
    expect(page.get_by_role("link", name="Harbour studio", exact=True)).to_be_visible()
    with page.expect_download() as download:
        button("Download library backup").first.click()
    backup = json.loads(download.value.path().read_text())
    assert backup["format"] == "openplan3d-library"
    assert json.loads(backup["projects"][project["id"]])["name"] == "Harbour studio"
    assert not errors and not external, (errors, external)
    print("Verified 2D editing, save/reload, JSON, 3D rendering, library backup and local requests")


if __name__ == "__main__":
    domain = sys.argv[1]
    dashboard = f"https://{domain}"
    origin = dashboard + ":13030"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1368, "height": 720})
        api = context.request
        for path in ["/", "/editor", "/api/handoffs"]:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                        headers={"Origin": dashboard}).ok
        exercise(context, origin)
        browser.close()
