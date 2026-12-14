"""Create a model through the proxy and reopen it in a fresh browser after restart."""

import io
import json
import re
import sys
import zipfile

from playwright.sync_api import expect, sync_playwright

origin, phase = sys.argv[1:]
dashboard = origin.rsplit(":", 1)[0]
api = "/api/shared-projects"
expect.set_options(timeout=30000)


def verify_gear():
    projects = client.get(api).json()["projects"]
    assert len(projects) == 1, projects
    project = projects[0]
    assert project["fileName"].endswith(".lyl")
    preview = client.get(project["thumbnailUrl"])
    assert preview.ok and preview.body().startswith(b"\x89PNG\r\n\x1a\n")
    data = client.get(api, params={"fileName": project["fileName"]})
    assert data.ok
    with zipfile.ZipFile(io.BytesIO(data.body())) as archive:
        model = json.loads(archive.read("project.json"))
    state = next(s for s in model["states"] if s["id"] == model["sceneStateId"])
    shape = state["nodes"][0]["definition"]
    assert shape["kind"] == "gear" and shape["teeth"] == 12
    return project["name"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1520, "height": 720},
                                  screen={"width": 2000, "height": 1100})
    client = context.request
    for path in ("/", api):
        assert client.get(path, max_redirects=0).status in (302, 303, 307, 401, 403)
    login = client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                        headers={"Origin": dashboard})
    assert login.ok
    assert client.get("/api/layerling-mcp?status").json() == {"remote": False}
    assert client.post("/api/server-defaults").json()["newDesignsOnServer"] == "on"
    assert client.post(api + "?folder=invalid", headers={"Origin": "https://other.invalid"}).status == 403
    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        expect(page.get_by_role("checkbox", name="New designs on the server")).to_be_checked()
        page.get_by_role("button", name="Create new 3D design").click()
        page.get_by_role("button", name="Add shape", exact=True).click()
        page.get_by_role("button", name="Gear", exact=True).click()
        # The default placement mode follows the pointer until the workplane is clicked.
        page.mouse.click(755, 399)
        expect(page.get_by_role("complementary", name="Gear settings")).to_be_visible()
        # Server autosave runs once the editor has been idle for five seconds.
        for _ in range(60):
            if any(item.get("thumbnailUrl") for item in client.get(api).json()["projects"]):
                break
            page.wait_for_timeout(1000)
        else:
            raise AssertionError("The editor did not save a server preview")
        verify_gear()
    else:
        name = verify_gear()
        page.get_by_role("button", name=re.compile("^" + re.escape(name) + " ")).click()
        expect(page.get_by_role("textbox", name="Design name")).to_have_value(name)
        expect(page.get_by_role("region", name="Workplane")).to_be_visible()
        page.keyboard.press("Control+e")
        expect(page.get_by_role("button", name="Export STL", exact=True)).to_be_enabled()
        with page.expect_response(lambda r: "exportFile=" in r.url) as export:
            page.get_by_role("button", name="Save to the server").click()
        assert export.value.status == 201
        saved = export.value.json()["file"]
        assert saved["fileName"].endswith(".stl") and saved["size"] > 84
    browser.close()
    print("Verified the server design and its preview after", phase)
