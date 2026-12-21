"""Import a local recording on Umbrel, split it with Demucs and reopen it."""
import io
import math
import struct
import sys
import time
import wave
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def recording():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as track:
        track.setparams((1, 2, 44100, 0, "NONE", "NONE"))
        frames = bytearray()
        for sample in range(44100 * 8):
            t = sample / 44100
            beat = t % 0.5
            note = (220, 277, 330, 440, 392, 330, 293, 247)[int(2 * t) % 8]
            value = (math.sin(math.tau * note * beat) * math.exp(-beat * 5)
                     + 0.4 * math.sin(math.tau * 66 * t)
                     + math.sin(math.tau * 85 * beat) * math.exp(-beat * 39))
            frames.extend(struct.pack("<h", int(11000 * value)))
        track.writeframes(frames)
    return buf.getvalue()


def checked(response):
    assert response.ok, (response.url.split("?")[0], response.status, response.text()[:300])
    return response.json()


domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18957"
password = sys.stdin.readline().strip()
job_file = Path(fixture, "job-id")
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 860})
    client = context.request
    for route in ["/", "/api/health", "/api/settings", "/api/jobs"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    health = checked(client.get("/api/health"))
    assert health["name"] == "StemDeck" and health["status"] == "ok" and health["version"] == "0.22.6", health
    assert health["ffmpeg_configured"] and not health["ffmpeg_too_old"]
    settings = checked(client.get("/api/settings"))
    assert settings["allow_network"] and not settings["auto_delete_jobs"] and not settings["online_sources"]
    print("Verified HTTPS, Umbrel login, FFmpeg and server settings")
    if stage == "install":
        headers = {"Origin": origin}
        checked(client.post("/api/settings", headers=headers, data={"idle_unload_minutes": 3, "stem_format": "wav"}))
        response = client.post("/api/jobs", headers=headers, multipart={
            "file": {"name": "Night Train.wav", "mimeType": "audio/wav", "buffer": recording()},
        })
        job_id = checked(response)["job_id"]
        job_file.write_text(job_id)
        previous = ""
        for attempt in range(180):
            job = checked(client.get(f"/api/jobs/{job_id}"))
            if job["status"] != previous:
                previous = job["status"]
                print("Separation", previous)
            if job["status"] == "done":
                break
            assert previous not in {"error", "failed", "cancelled", "unavailable"}, job.get("error")
            time.sleep(3)
        else:
            raise TimeoutError("Demucs did not finish in nine minutes")
    else:
        job_id = job_file.read_text()
        assert settings["idle_unload_minutes"] == 3
        assert checked(client.get(f"/api/jobs/{job_id}"))["status"] == "done"
    for name in ("vocals", "bass", "drums", "piano", "guitar", "other"):
        response = client.get(f"/api/jobs/{job_id}/stems/{name}.wav", headers={"Range": "bytes=0-63"})
        assert response.status == 206 and response.body()[:4] == b"RIFF", (name, response.status)
    print("Six separate audio streams available with byte ranges")
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && typeof AudioWorkletNode === 'function'")
    page.locator(f'.cat-item[data-id="{job_id}"]').first.click(timeout=45000)
    page.wait_for_function(r"""() => !/\/\s*00:00\s*$/.test(
        document.querySelector('#t-time')?.textContent || '00:00 / 00:00')""", timeout=45000)
    print("Studio loaded the track", stage)
    browser.close()
