"""Sign in through the Umbrel gateway and process a real audio sample."""
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18953"
password, app_password = sys.stdin.read().splitlines()
fixture = Path(fixture)
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/login", "/audio/1", "/recording/1/download/transcript"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/login")
    assert page.evaluate("window.isSecureContext && !!navigator.mediaDevices?.getUserMedia")
    expect(page.locator('a[href="/register"]')).to_have_count(0)
    page.locator("#email").fill("admin@example.com")
    page.locator("#password").fill(app_password)
    page.locator("#submit").click()
    csrf = page.locator('meta[name="csrf-token"]')
    expect(csrf).to_have_count(1)
    assert any(c["name"] == "__Host-speakr_session" and c["secure"] and c["httpOnly"]
               for c in context.cookies())
    print("Signed in to Speakr over HTTPS")
    if stage == "install":
        headers = {"X-CSRFToken": csrf.get_attribute("content"), "Origin": origin, "Referer": origin + "/"}
        result = client.post("/upload", headers=headers, multipart={
            "file": {"name": "speech.wav", "mimeType": "audio/wav", "buffer": (fixture / "speech.wav").read_bytes()}
        })
        assert result.status == 202, result.status
        rid = int(result.json()["id"])
        (fixture / "id").write_text(str(rid))
        for _ in range(120):
            status = client.get(f"/status/{rid}").json()["status"]
            if status in ("COMPLETED", "FAILED"):
                break
            time.sleep(2)
        assert status == "COMPLETED", status
    else:
        rid = int((fixture / "id").read_text())
    audio = client.get(f"/audio/{rid}", headers={"Range": "bytes=0-63"})
    assert audio.ok and len(audio.body()) >= 64
    transcript = client.get(f"/recording/{rid}/download/transcript")
    assert transcript.ok and "your country" in transcript.text().lower(), transcript.status
    assert client.get("/admin").ok
    print("Recording playback and local Whisper transcript verified", stage)
    browser.close()
