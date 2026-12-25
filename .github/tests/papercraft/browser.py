"""Exercise the actual WebAssembly app through the authenticated Umbrel proxy."""
import base64
import hashlib
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def verify_app(page, context, phase, fixture):
    page.wait_for_selector("#loading", state="detached", timeout=90000)
    page.wait_for_function(
        """() => window.wasmBindings && document.querySelector('#the_canvas_id')?.width >= 1000"""
    )
    urls = page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name)""")
    wasm = next(url for url in urls if url.endswith(".wasm"))
    resp = context.request.get(wasm, timeout=120000)
    assert resp.ok and resp.headers["content-type"] == "application/wasm"
    assert hashlib.sha256(resp.body()).hexdigest() == "a5ecdfcdd9032102729db244584f5a403cfe86e6823b0e06b546f48a79dca974"
    for path in ("/web.zip", "/cache/web.zip", "/nginx.conf"):
        assert context.request.get(path).status == 404
    assert context.request.get("/licenses/LICENSE-brand.txt").ok
    # The Rust UI renders the welcome screen and profile dialog entirely on a canvas.
    # Check the profile and PDF in IndexedDB instead of comparing rendered pixels.
    page.evaluate("""() => {
        window.savedNotes = async () => {
            const read = req => new Promise((ok, fail) => {
                req.onsuccess = () => ok(req.result)
                req.onerror = () => fail(req.error)
            })
            if (!(await indexedDB.databases()).some(db => db.name === 'papercraft_storage')) return {}
            const db = await read(indexedDB.open('papercraft_storage'))
            try {
                const get = name => db.transaction(name).objectStore(name)
                const state = JSON.parse((await read(get('meta').get('global'))) || '{}')
                return {
                    owner: state.local_profiles?.some(p => p.nickname === "River"),
                    total: await read(get('notebooks').count()),
                    pdf: await read(get('blobs').count())
                }
            } finally { db.close() }
        }
    }""")
    def wait_for_storage(with_pdf):
        for _ in range(150):
            saved = page.evaluate("savedNotes()")
            if saved.get("owner") and (not with_pdf or (saved["total"] >= 2 and saved["pdf"] >= 1)):
                return saved
            page.wait_for_timeout(400)
        raise AssertionError(f"Missing profile or PDF after {phase}, got {saved}")

    if phase == "install":
        def tap(x, y):
            page.mouse.move(x, y)
            page.wait_for_timeout(300)
            page.mouse.click(x, y, delay=300)
            page.wait_for_timeout(650)

        page.wait_for_timeout(1500)
        tap(679, 613)
        page.wait_for_function("() => document.activeElement?.tagName === 'INPUT'")
        page.keyboard.type("River", delay=100)
        page.wait_for_timeout(500)
        tap(821, 465)
        wait_for_storage(with_pdf=False)
        sample = context.new_page()
        sample.set_content("<h1>River survey</h1><p>Measure the water level at noon.</p>")
        pdf = sample.pdf()
        sample.close()
        page.bring_to_front()
        page.evaluate("""bytes => {
            const dataTransfer = new DataTransfer()
            const bytesArray = Uint8Array.from(atob(bytes), c => c.charCodeAt(0))
            dataTransfer.items.add(new File([bytesArray], 'River survey.pdf', {type: 'application/pdf'}))
            for (const type of ['dragenter', 'dragover', 'drop']) {
                document.querySelector('canvas').dispatchEvent(new DragEvent(type, {
                    bubbles: true, cancelable: true, dataTransfer, clientX: 710, clientY: 430
                }))
            }
        }""", base64.b64encode(pdf).decode())
    info = wait_for_storage(with_pdf=True)
    print(f"{phase} - loaded WebAssembly, local profile, {info['total']} notebooks and PDF data")
    if phase == "install":
        # Save only the app's local IndexedDB, never the temporary Umbrel login.
        state = context.storage_state(indexed_db=True)
        profiles = [origin for origin in state["origins"] if origin["origin"] == page.evaluate("location.origin")]
        assert len(profiles) == 1
        (fixture / "notebooks.json").write_text(json.dumps({"cookies": [], "origins": profiles}))


def main():
    domain, phase, fixture = sys.argv[1:]
    fixture = Path(fixture)
    owner = sys.stdin.readline().strip()
    assert owner
    base = f"https://{domain}"
    origin = base + ":6684"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        context = browser.new_context(
            base_url=origin, locale="en-US", viewport={"width": 1360, "height": 770},
            storage_state=fixture / "notebooks.json" if phase == "restart" else None,
        )
        api = context.request
        for path in ("/", "/index.html", "/licenses/LICENSE-brand.txt", "/privacy/"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(60000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open PaperCraft", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_app(page, context, phase, fixture)
        browser.close()


if __name__ == "__main__":
    main()
