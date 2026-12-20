"""Test both login layers and file persistence on an isolated Umbrel."""
import sys
from playwright.sync_api import sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18525"
owner, credential = sys.stdin.read().splitlines()
headers = {"Origin": origin, "X-Requested-With": "XmlHttpRequest"}
sample = b"North loop, 8 km, return by the lake.\n"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/admin/", "/api/config", "/api/files/ls?path=/", "/s/test"]:
        status = client.get(route, max_redirects=0).status
        assert status in (302, 303, 307, 308, 401, 403), (route, status)
    assert client.post(base + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": base}).ok
    assert client.get("/healthz").json()["status"] == "pass"
    cfg = client.get("/api/config").json()["result"]
    assert cfg["version"] == "387647097bc008b63895d07e768515e99569bd6b"
    assert cfg["auth"] == ["Umbrel"] and cfg["share_default_access"] == "viewer"
    assert [c["type"] for c in cfg["connections"]] == ["sftp", "samba", "local", "webdav", "s3"]
    assert client.get("/api/files/ls?path=/", headers=headers).status in (401, 403)
    page = context.new_page()
    page.set_default_timeout(60000)
    assert page.goto("/", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.get_by_role("button", name="Umbrel", exact=True).click()
    page.locator(".component_page_connection_form form button.emphasis").click()
    field = page.locator("input[type=password]")
    field.fill(credential)
    field.press("Enter")
    page.wait_for_url("**/files/**")
    page.locator(".component_filesystem").wait_for(state="attached")
    print("Signed in through Umbrel and the Filestash folder login after", phase)
    if phase == "install":
        response = client.post("/api/files/save?path=/route.txt", data=sample, headers=headers)
        assert response.ok, response.status
        page.reload(wait_until="domcontentloaded")
    page.locator(".component_thing").filter(has_text="route.txt").first.wait_for()
    response = client.get("/api/files/cat?path=/route.txt", headers=headers)
    assert response.ok and response.body() == sample
    assert client.post("/admin/api/session", data={"password": credential}, headers=headers).ok
    assert client.get("/admin/api/session", headers=headers).json()["result"] is True
    print("Verified folder contents, download and admin access after", phase)
    browser.close()
