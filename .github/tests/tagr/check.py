"""Exercise the browser and the API with two generated audio files."""
import io
import math
import struct
import sys
import time
import wave
import zipfile

from playwright.sync_api import expect, sync_playwright


def track():
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 22050, 0, "NONE", ""))
        audio.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(i / 10))) for i in range(44100)))
    return data.getvalue()


def scan(api):
    job_id = api.post("/api/scan/start", data={"mode": "full"}).json()["job"]["id"]
    for _ in range(60):
        job = api.get("/api/scan/status/" + job_id).json()["job"]
        if job["status"] != "running":
            assert job["status"] == "completed" and not job["result"]["errors"], job
            return
        time.sleep(1)
    raise TimeoutError("Library scan did not finish")


def download(api, ids):
    target = {"mode": "ids", "songIds": ids}
    item = api.post("/api/downloads", data={"target": target}).json()["download"]
    result = api.get("/api/downloads/" + item["id"])
    assert result.ok and len(result.body()) == item["totalBytes"]
    return result.body()


def check(browser, origin, stage):
    context = browser.new_context(base_url=origin, locale="en-US")
    page = context.new_page()
    api = context.request
    assert api.get("/api/songs", max_redirects=0).status in (302, 307, 401, 403)
    assert api.post("/api/uploads", data=track()).status in (401, 403)
    page.goto("/")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(sys.stdin.read().strip())
    page.locator("#password").press("Enter")
    page.wait_for_url("**/library**")
    assert api.get("/api/auth/session").json()["user"]["role"] == "admin"
    assert not api.get("/api/insights").json()["status"]["enabled"]
    assert [f["folder"] for f in api.get("/api/folders").json()["folders"]] == ["/music/Library"]

    if stage == "install":
        page.get_by_role("button", name="Scan library").click()
        expect(page.get_by_text("Welcome to Tagr", exact=True)).to_have_count(0, timeout=30000)
        data = api.get("/api/songs").json()["files"]
        assert [s["fileName"] for s in data] == ["First.wav"]
        song = data[0]["id"]
        changed = api.patch(f"/api/songs/{song}", data={"title": "North Sea", "artist": "Daybreak"})
        assert changed.json()["song"]["title"] == "North Sea"
        upload = api.post("/api/uploads", params={"folderPath": "/music/Library", "fileName": "Second.wav"},
                          data=track())
        assert upload.json()["success"]
    elif stage == "switch":
        scan(api)
        data = api.get("/api/songs").json()["files"]
        assert [s["fileName"] for s in data] == ["Harbour.wav"]
        reply = api.patch("/api/songs/" + str(data[0]["id"]), data={"title": "Harbour Lights"})
        assert reply.json()["song"]["title"] == "Harbour Lights"
        return

    page.reload()
    expect(page.get_by_text("North Sea", exact=True).first).to_be_visible(timeout=20000)
    songs = {s["fileName"]: s for s in api.get("/api/songs").json()["files"]}
    assert sorted(songs) == ["First.wav", "Second.wav"]
    first = songs["First.wav"]["id"]
    sample = api.get(f"/api/songs/{first}/audio", headers={"Range": "bytes=0-63"})
    assert sample.status == 206 and sample.body().startswith(b"RIFF") and len(sample.body()) == 64
    edited = download(api, [first])
    assert b"North Sea" in edited and b"Daybreak" in edited
    with zipfile.ZipFile(io.BytesIO(download(api, [first, songs["Second.wav"]["id"]]))) as saved:
        assert saved.read("First.wav") == edited and saved.read("Second.wav") == track()


if sys.argv[1] == "sample":
    sys.stdout.buffer.write(track())
else:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        check(browser, *sys.argv[1:])
        browser.close()
    print("Tagr passed", sys.argv[2])
