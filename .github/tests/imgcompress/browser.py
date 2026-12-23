"""Check ImgCompress through the disposable Umbrel host's HTTPS proxy."""
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28421"
owner = sys.stdin.readline().strip()
saved = Path(fixture) / "job.json"
expect.set_options(timeout=45000)


def check_access(api):
    for path in ("/", "/api/health/backend", "/config/runtime.json"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok


def enter(page):
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open ImgCompress", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.get_by_test_id("supported-formats-count").first).to_have_text(re.compile(r"[1-9]\d+"))
    api = page.request
    cfg = api.get("/config/runtime.json").json()
    assert cfg["MAX_UPLOAD_SIZE_MB"] == ("1024" if phase == "install" else "256")
    assert cfg["DISABLE_STORAGE_MANAGEMENT"] == cfg["DISABLE_UPDATE_CHECK"] == "true"
    for path in ("storage_info", "container_files", "logs/backend"):
        assert api.get("/api/" + path).status == 403
    assert api.post("/api/force_cleanup").status == 403


def check_zip(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert set(archive.namelist()) == {"light.webp", "dark.webp"}
        for name in archive.namelist():
            image = archive.read(name)
            assert image[:4] == b"RIFF" and image[8:12] == b"WEBP"


def convert(page):
    api = page.request
    picture = api.get("/mascot.jpg").body()
    dark = api.get("/mascot_dark.jpg").body()
    assert picture.startswith(b"\xff\xd8") and dark.startswith(b"\xff\xd8")
    page.locator("#outputFormat").click()
    page.get_by_role("option", name=re.compile("WebP", re.I)).click()
    page.get_by_test_id("dropzone-input").set_input_files([
        {"name": "light.jpg", "mimeType": "image/jpeg", "buffer": picture},
        {"name": "dark.jpg", "mimeType": "image/jpeg", "buffer": dark},
    ])
    expect(page.get_by_test_id("dropzone-added-file")).to_have_count(2)
    page.get_by_test_id("resize-width-switch").click()
    page.get_by_test_id("resize-width-input").fill("320")
    with page.expect_response(lambda r: r.request.method == "POST" and r.url == origin + "/api/jobs") as start:
        page.get_by_test_id("convert-btn").click()
    assert start.value.status == 202
    job = start.value.json()
    expect(page.get_by_test_id("drawer-uploaded-file-item-link")).to_have_count(2)
    with page.expect_download() as download:
        page.get_by_test_id("drawer-download-all-as-zip-btn").click()
    check_zip(download.value.path().read_bytes())
    saved.write_text(json.dumps({"id": job["id"], "token": job["token"]}))
    print("Converted two JPEGs to WebP and downloaded their ZIP")
    return picture


def check_result(api):
    job = json.loads(saved.read_text())
    path = "/api/jobs/" + job["id"]
    headers = {"X-Job-Token": job["token"]}
    assert api.get(path).status == api.get(path + "/zip").status == 404
    assert api.get(path, headers=headers).json()["status"] == "done"
    check_zip(api.get(path + "/zip", headers=headers).body())
    print(phase, "verified protected job and result archive")


def remove_background(api, picture):
    response = api.post("/api/jobs", multipart={
        "format": "png", "use_rembg": "true",
        "files[]": {"name": "captain.jpg", "mimeType": "image/jpeg", "buffer": picture},
    })
    assert response.status == 202
    job = response.json()
    path = "/api/jobs/" + job["id"]
    headers = {"X-Job-Token": job["token"]}
    for _ in range(180):
        state = api.get(path, headers=headers).json()
        if state["status"] == "done":
            name, = state["result"]["converted_files"]
            data = api.get(path + "/files/" + name, headers=headers).body()
            assert data.startswith(b"\x89PNG\r\n\x1a\n") and data[25] == 6
            print("Local U²-Net model produced an RGBA PNG")
            return
        assert state["status"] in ("running", "queued"), state["status"]
        time.sleep(1)
    raise TimeoutError("Background removal did not finish")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                  viewport={"width": 1440, "height": 960})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    check_access(context.request)
    page = context.new_page()
    enter(page)
    if phase == "install":
        photo = convert(page)
        remove_background(context.request, photo)
    check_result(context.request)
    browser.close()
