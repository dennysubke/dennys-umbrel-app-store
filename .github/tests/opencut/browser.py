"""Install a moving test clip, persist a timeline and decode the exported result."""
import base64
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright

local = sys.argv[1] == "localhost"
dashboard = f"https://{sys.argv[1]}"
origin = "http://127.0.0.1:4817" if local else dashboard + ":8982"
clip = Path(__file__).with_name("sample.webm")
expect.set_options(timeout=20000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None,
                                 args=["--enable-unsafe-swiftshader"])
    context = browser.new_context(base_url=origin, viewport={"width": 1440, "height": 810})
    client = context.request
    if not local:
        assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-opencut-host"}, headers={"Origin": dashboard}).ok
        assert client.get("/api/feedback").status == 404
        assert client.get("/assets/missing.js").status == 404
        assert client.get("/LICENSE.txt").ok
    errors, unexpected, wasm = [], [], []
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: wasm.append(r.headers.get("content-type", ""))
            if "opencut_wasm_bg-" in r.url else None)
    page.on("request", lambda r: unexpected.append(r.url[:120]) if r.url.startswith("http") and
            (not r.url.startswith(origin + "/") or r.method != "GET") else None)
    page.goto("/")
    assert page.evaluate("window.isSecureContext && !!navigator.storage.getDirectory")
    button = lambda name: page.get_by_role("button", name=name, exact=True)
    button("New project").click()
    page.wait_for_url("**/editor/*")
    name = page.locator("header input")
    name.click()
    name.fill("Orbit test")
    name.press("Enter")
    with page.expect_file_chooser() as picker:
        button("Import").click()
    picker.value.set_files(clip)
    button("Add to timeline").click()
    expect(page.get_by_text("Position X", exact=True)).to_be_visible()
    # Leave via the app menu so that its save operation completes before checking the library.
    page.locator("header button").first.click()
    page.get_by_text("Exit project", exact=True).click()
    page.wait_for_url("**/projects")
    page.get_by_text("Orbit test", exact=True).click()
    page.wait_for_url("**/editor/*")
    page.reload()
    expect(name).to_have_value("Orbit test")
    expect(button("Add to timeline")).to_be_visible()
    assert page.evaluate("""async () => {
        const root = await navigator.storage.getDirectory()
        const dir = await root.getDirectoryHandle('media-files-' + location.pathname.split('/')[2])
        for await (const file of dir.values()) if ((await file.getFile()).size > 0) return true
        return false
    }""")
    button("Export").click()
    page.get_by_text("Format", exact=True).click()
    page.locator("#webm").click()
    with page.expect_download(timeout=60000) as download:
        button("Export").last.click()
    video = download.value.path().read_bytes()
    assert video.startswith(bytes.fromhex("1a45dfa3"))
    # Decode a blue frame. A blank GPU surface or a corrupt file must fail this test.
    pixel = page.evaluate("""async data => {
        const v = document.createElement('video')
        v.muted = true
        v.src = "data:video/webm;base64," + data
        await v.play()
        const canvas = document.createElement('canvas')
        const ctx = canvas.getContext('2d')
        ctx.drawImage(v, 0, 0)
        return [v.videoWidth, v.videoHeight, v.duration, ...ctx.getImageData(5, 5, 1, 1).data]
    }""", base64.b64encode(video).decode())
    assert pixel[:2] == [320, 180] and pixel[2] > 0.5 and pixel[5] > 150, pixel
    assert wasm and all(t.startswith("application/wasm") for t in wasm), wasm
    assert not errors and not unexpected, (errors, unexpected)
    browser.close()
    print("Verified local media storage and video export", pixel, len(video))
