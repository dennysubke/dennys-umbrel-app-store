"""Exercise a new installation and a cold restart through Umbrel HTTPS."""
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28402"
owner = sys.stdin.readline().strip()
password = sys.stdin.readline().strip()
email = "owner@example.invalid"
playlist = "Weekend watchlist"
expect.set_options(timeout=45000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for target in ("/", "/api/auth/register/status", "/api/version/server", "/live/hls/sample"):
        res = client.get(target, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], target
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open TypeType").click()
        page.wait_for_url(origin + "/**")
    assert urlsplit(page.url).netloc == domain + ":28402"
    print("Umbrel login and HTTPS verified")

    def get(path, headers=None):
        response = client.get("/api/" + path, headers=headers)
        assert response.ok, (path, response.status)
        return response.json()

    for component in ("web", "server", "token", "downloader", "live"):
        version = get("version/" + component)["version"]
        print(component, version)
        assert version.lstrip("v") == "1.24.1", component
    assert get("instance")["twitch"]["enabled"] is True
    assert get("health")["status"] == "ok"
    status = get("auth/register/status")
    assert status["bootstrapAvailable"] == (phase == "install")
    if phase == "install":
        page.goto("/register", wait_until="domcontentloaded")
        form = page.locator('form:has(input[autocomplete="new-password"])')
        expect(form).to_be_visible()
        form.locator('input[autocomplete="name"]').fill("UmbrelOwner")
        form.locator('input[type="email"]').fill(email)
        form.locator('input[type="password"]').fill(password)
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  urlsplit(r.url).path == "/api/auth/register") as pending:
            form.locator('button[type="submit"]').click()
        assert pending.value.ok, pending.value.status
        assert not get("auth/register/status")["bootstrapAvailable"]
        print("Created the first user through the web form")
    # Registration navigates to the import screen, which can discard the
    # response body in Chromium. Test a new login on both runs instead.
    page.close()
    result = client.post("/api/auth/login", headers={"Origin": origin},
                         data={"email": email, "password": password})
    assert result.ok, result.status
    assert any(c["name"] == "refresh_token" and c["secure"] and c["httpOnly"]
               for c in context.cookies(origin))
    headers = {"Authorization": "Bearer " + result.json()["accessToken"], "Origin": origin}
    assert get("auth/me", headers)["role"] == "admin"
    if phase == "install":
        created = client.post("/api/playlists", data={"name": playlist}, headers=headers)
        assert created.status == 201, created.status
    assert any(p["name"] == playlist for p in get("playlists", headers))
    print("Verified admin role, secure cookie and saved playlist on", phase)
    if phase == "restart":
        url = "/api/downloader/jobs/fixture/artifact"
        sample = Path(".github/tests/opencut/sample.webm").read_bytes()
        download = client.get(url, headers=headers)
        assert download.status == 200 and download.body() == sample
        stream = url + "?download=0"
        chunk = client.get(stream, headers={**headers, "Range": "bytes=0-63"})
        assert chunk.status == 206 and chunk.body() == sample[:64]
        player = context.new_page()
        player.goto("/api/health")
        size = player.evaluate("""async url => {
            const video = document.createElement('video')
            video.muted = true
            document.body.append(video)
            video.src = url
            const done = new Promise((resolve, reject) => {
                video.onended = () => resolve([video.videoWidth, video.videoHeight])
                video.onerror = () => reject(new Error('Cannot decode restored media'))
                setTimeout(() => reject(new Error('Video timed out')), 15000)
            })
            await video.play()
            return done
        }""", stream)
        assert size == [320, 180]
        print("Restored file, byte ranges and VP9 playback through Umbrel HTTPS verified")
    browser.close()
