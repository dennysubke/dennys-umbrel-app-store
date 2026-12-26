"""Exercise the actual WebAssembly app through the authenticated Umbrel proxy."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import secrets
import time

from playwright.sync_api import sync_playwright


WASM_HASHES = {
    "0.16.0": "a5ecdfcdd9032102729db244584f5a403cfe86e6823b0e06b546f48a79dca974",
    "0.16.2": "cae826e940f9de10daac57228f7203530a17d6eec76a1df45aeb6a934acd6e9f",
}


def verify_app(page, context, phase, fixture, version):
    page.wait_for_selector("#loading", state="detached", timeout=90000)
    page.wait_for_function(
        """() => window.wasmBindings && document.querySelector('#the_canvas_id')?.width >= 1000"""
    )
    urls = page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name)""")
    wasm = next(url for url in urls if url.endswith(".wasm"))
    resp = context.request.get(wasm, timeout=120000)
    assert resp.ok and resp.headers["content-type"] == "application/wasm"
    assert hashlib.sha256(resp.body()).hexdigest() == WASM_HASHES[version]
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
    if phase != "restart":
        # Save only the app's local IndexedDB, never the temporary Umbrel login.
        state = context.storage_state(indexed_db=True)
        profiles = [origin for origin in state["origins"] if origin["origin"] == page.evaluate("location.origin")]
        assert len(profiles) == 1
        (fixture / "notebooks.json").write_text(json.dumps({"cookies": [], "origins": profiles}))


def sync_request(page, route, payload=None, token=None, expected=200):
    # Use browser fetch so the proxy receives the session cookie and bearer
    # credentials under the same rules as the WebAssembly client.
    result = page.evaluate("""async ({route, payload, token}) => {
        const headers = {Accept: 'application/json'}
        if (token) headers.Authorization = 'Bearer ' + token
        if (payload) headers['Content-Type'] = 'application/json'
        const r = await fetch('/api/v1/' + route, {
            method: payload ? 'POST' : 'GET', mode: 'cors', headers,
            body: payload ? JSON.stringify(payload) : undefined
        })
        return {status: r.status, data: await r.json().catch(() => null)}
    }""", dict(route=route, payload=payload, token=token))
    assert result["status"] == expected, (route, result["status"])
    return result["data"]


def verify_sync(browser, first, phase, fixture, base, origin, owner, version):
    health = sync_request(first, "health")
    assert health["protocol_version"] == 15 and health["registration_open"]
    assert health["version"] == version and health["server_id"]
    sync_request(first, "sync/pull?since=0", expected=401)
    state = fixture / "sync-test.json"
    if phase == "install":
        state.write_text(json.dumps({"server": health["server_id"], "password": secrets.token_hex(18)}))
        state.chmod(0o600)
    saved = json.loads(state.read_text())
    assert health["server_id"] == saved["server"]
    credentials = {"email": "river@example.org", "username": "riversurvey", "password": saved["password"]}
    if phase == "install":
        account = sync_request(first, "auth/register", credentials, expected=201)
        token = account["access_token"]
        stamps = int(time.time() * 1000)
        label = {"text": "Water level at noon", "x": 20.0, "y": 45.0, "size": 20.0,
                 "color": {"r": 0.08, "g": 0.2, "b": 0.32, "a": 1.0}, "angle_degrees": 0.0, "z_order": 1}
        paper = {"width": 1200, "height": 1600, "paper_template": "Dotted", "paper_color": "PureWhite"}
        notebook = dict(paper, id="river-survey", title="River survey", cover="SunburstWaves",
                        created_at_ms=stamps, updated_at_ms=stamps, next_stroke_id=10,
                        pages=[dict(paper, strokes=[], texts=[label])], current_page=0)
        pushed = sync_request(first, "sync/push", {
            "client_cursor": 0, "device_name": "Field computer",
            "changes": [{"notebook_id": notebook["id"], "base_version": 0, "deleted": False,
                         "updated_at_ms": stamps, "content_hash": "", "document": notebook}]
        }, token)
        assert not pushed["conflicts"] and pushed["accepted"][0]["notebook_id"] == notebook["id"]

    # A separate browser profile must obtain its own Umbrel and notebook sessions.
    other = browser.new_context(base_url=origin, locale="en-US")
    second = open_app(other, base, origin, owner)
    token = sync_request(second, "auth/login", credentials)["access_token"]
    library = sync_request(second, "sync/pull?since=0", token=token)
    assert len(library["notebooks"]) == 1
    book = library["notebooks"][0]
    assert book["title"] == "River survey" and book["notebook_id"] == "river-survey"
    assert book["document"]["pages"][0]["texts"][0]["text"] == "Water level at noon"
    other.close()
    print(f"{phase} - authenticated sync, notebook content and server identity verified in a separate browser profile")


def open_app(context, base, origin, owner):
    api = context.request
    for path in ("/", "/index.html", "/licenses/LICENSE-brand.txt", "/privacy/", "/api/v1/health", "/api/v1/sync/pull"):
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
    return page


def main():
    domain, phase, fixture, version = sys.argv[1:]
    fixture = Path(fixture)
    owner = sys.stdin.readline().strip()
    assert owner
    base = f"https://{domain}"
    origin = base + ":6684"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        context = browser.new_context(
            base_url=origin, locale="en-US", viewport={"width": 1360, "height": 770},
            storage_state=fixture / "notebooks.json" if phase != "install" else None,
        )
        page = open_app(context, base, origin, owner)
        verify_app(page, context, phase, fixture, version)
        verify_sync(browser, page, phase, fixture, base, origin, owner, version)
        browser.close()


if __name__ == "__main__":
    main()
