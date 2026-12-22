"""Verify the Umbrel login boundary and Omoide's library in a real browser."""
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28405"
owner = sys.stdin.readline().strip()
expect.set_options(timeout=30000)


def get_json(path):
    result = client.get(path, max_redirects=0)
    assert result.ok, (path, result.status)
    return result.json()


def scan():
    response = client.post("/api/tasks/scan", headers={"Origin": origin})
    assert response.ok, response.status
    task_id = response.json()["id"]
    for _ in range(90):
        task = get_json(f"/api/tasks/{task_id}")
        if task["status"] in {"completed", "failed", "cancelled"}:
            assert task["status"] == "completed" and not task["failure_count"], task["status"]
            return
        time.sleep(1)
    raise TimeoutError("Scan did not complete")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/images", "/api/config/", "/api/media/", "/thumbnails/media/1/1.jpg",
                  "/originals/Trip/omoide.png"]:
        result = client.get(route, max_redirects=0)
        assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Omoide").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    settings = get_json("/api/config/")
    general = settings["general"]
    assert general["is_docker"] and general["domain"] == origin
    assert general["models_dir"] == "/app/data/.omoide/models"
    assert [item["path"] for item in general["media_dirs"]] == ["/app/media"]
    assert not general["enable_people"] and not general["write_location_to_files"]
    assert not settings["processors"]["image_embedding_processor_active"]
    assert not settings["processors"]["face_processor_active"] and not settings["tagging"]["auto_tagging"]

    if phase == "install":
        assert get_json("/api/media/")["items"] == []
        scan()
    media = {item["filename"]: item for item in get_json("/api/media/")["items"]}
    assert set(media) == {"omoide.png", "clip.mp4"}, sorted(media)
    assert media["clip.mp4"]["duration"] > 0
    for name, view in [("clip.mp4", "Videos"), ("omoide.png", "Images")]:
        item = media[name]
        assert item["path"] == f"/app/media/Trip/{name}"
        thumb = client.get("/thumbnails/" + item["thumbnail_path"])
        assert thumb.ok and thumb.headers["content-type"].startswith("image/")
        page.goto("/" + view.lower(), wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name=view, exact=True)).to_be_visible()
        card = page.locator(f'.media-grid [data-media-id="{item["id"]}"]')
        expect(card).to_be_visible()
        card.locator("img").first.evaluate("img => img.decode()")

    if phase == "install":
        with page.expect_response(lambda r: r.request.method == "PATCH" and r.url.endswith("/favorite")) as saved:
            card.get_by_role("button", name="Add to favorites", exact=True).click()
        assert saved.value.ok
    expect(card.get_by_role("button", name="Remove from favorites", exact=True)).to_be_visible()
    photo = get_json(f'/api/media/{media["omoide.png"]["id"]}')["media"]
    assert photo["is_favorite"]
    page.get_by_role("link", name="Favorites", exact=True).first.click()
    expect(page.get_by_role("heading", name="Favorites", exact=True)).to_be_visible()
    expect(card).to_be_visible()
    print("Verified login, image and video previews and saved favorite on", phase)
    browser.close()
