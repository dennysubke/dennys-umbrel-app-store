"""Verify the proxied app can convert and download a file without uploading it."""
import base64
import sys
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright


base = f"https://{sys.argv[1]}"
origin = f"{base}:53947"
password = sys.stdin.readline().strip()
expect.set_options(timeout=60000)


def check_route(route):
    request = route.request
    if request.url.startswith(origin + "/convert/") and request.method == "GET":
        route.continue_()
    else:
        unexpected.append((request.method, request.resource_type))
        route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ["/", "/convert/", "/convert/cache.json"]:
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    response = api.get("/", max_redirects=0)
    assert response.status == 302 and urljoin(origin + "/", response.headers["location"]) == origin + "/convert/"
    assert api.get("/convert/cache.json").json()
    assert api.post("/convert/", data=b"test").status in (403, 405)

    unexpected = []
    context.route("**/*", check_route)
    page = context.new_page()
    page.set_default_timeout(60000)
    response = page.goto("/convert/", wait_until="domcontentloaded")
    assert response.ok and response.headers["cross-origin-embedder-policy"] == "require-corp"
    assert page.evaluate("isSecureContext && crossOriginIsolated && typeof SharedArrayBuffer === 'function'")
    upload = page.locator("input[type=file]").first
    expect(upload).to_be_enabled()
    png = page.evaluate("""() => {
        const canvas = document.createElement('canvas')
        canvas.width = 64
        canvas.height = 48
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = '#1c77ff'
        ctx.fillRect(0, 0, canvas.width, canvas.height)
        return canvas.toDataURL('image/png').split(',')[1]
    }""")
    upload.set_input_files({"name": "sample.png", "mimeType": "image/png", "buffer": base64.b64decode(png)})
    page.get_by_label("Search output formats").fill("webp")
    page.locator(".format-card").filter(has_text=".WEBP").first.click()
    page.get_by_role("button", name="Convert", exact=True).click()
    save = page.get_by_role("button", name="Save 1 file", exact=True)
    expect(save).to_be_enabled()
    with page.expect_download() as result:
        save.click()
    download = result.value
    assert download.suggested_filename.lower().endswith(".webp")
    data = download.path().read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    size = page.evaluate("""async bytes => {
        const blob = new Blob([new Uint8Array(bytes)], {type: 'image/webp'})
        const image = await createImageBitmap(blob)
        return [image.width, image.height]
    }""", list(data))
    assert size == [64, 48], size
    assert not unexpected, unexpected
    print("Verified Umbrel authentication and isolated PNG to WebP conversion with local download")
    browser.close()
