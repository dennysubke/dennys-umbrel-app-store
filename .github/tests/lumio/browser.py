"""Exercise the same HTTPS endpoint as a studio owner and an independent visitor."""
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:7429"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "new-studio-password-7429"
email = "admin@lumio.local"
photo = Path(".github/tests/pixelfed/photos/earth.jpg").read_bytes()
base = "/api/v1"


def check(response):
    assert response.ok, f"Unexpected HTTP {response.status}"
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    studio = browser.new_context(base_url=origin, locale="en-US")
    api = studio.request
    assert api.get(f"{base}/auth/me").status == 401
    page = studio.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#email").fill(email)
    page.locator("#password").fill(initial if install else changed)
    page.locator("#password").press("Enter")
    page.wait_for_url("**/studio**", timeout=45000)
    assert check(api.get(f"{base}/auth/me"))["user"]["role"] == "owner"
    print("Studio login succeeded", flush=True)

    if install:
        gallery = check(api.post(f"{base}/galleries", data={"title": "Earth from orbit"}))["gallery"]
        gallery_id = gallery["id"]
        upload = check(api.post(f"{base}/uploads/init", data={
            "galleryId": gallery_id,
            "files": [{"filename": "earth.jpg", "sizeBytes": len(photo), "mimeType": "image/jpeg"}],
        }))["uploads"][0]
        url = upload["uploadUrl"]
        assert url.startswith(origin + "/lumio-media/t/")
        assert api.get(url.split("?")[0]).status == 403
        result = api.put(url, data=photo, headers=upload["headers"])
        assert result.ok, f"Signed upload returned {result.status}"
        check(api.post(f"{base}/uploads/complete", data={"fileId": upload["fileId"]}))
        check(api.patch(f"{base}/galleries/{gallery_id}", data={"status": "live", "publicAccess": False}))
        check(api.post(f"{base}/galleries/{gallery_id}/access", data={
            "label": "Client", "password": "view-this-shoot",
        }))
        print("Signed upload and private share created", flush=True)
    else:
        gallery, = check(api.get(f"{base}/galleries"))["galleries"]
        gallery_id = gallery["id"]
        assert gallery["title"] == "Earth from orbit"

    for _ in range(90):
        item, = check(api.get(f"{base}/galleries/{gallery_id}"))["gallery"]["files"]
        assert item["status"] != "failed", "Image processing failed"
        if item["status"] == "ready" and item["thumbUrl"]:
            break
        time.sleep(2)
    else:
        raise AssertionError("Worker did not produce a thumbnail")

    access, = check(api.get(f"{base}/galleries/{gallery_id}/access"))["accesses"]
    guest = browser.new_context(base_url=origin, locale="en-US").request
    path = f"{base}/g/{gallery['slug']}"
    assert guest.post(path + "/unlock", data={}).status == 403
    assert guest.post(path + "/unlock", data={"token": access["token"]}).status == 401
    check(guest.post(path + "/unlock", data={"token": access["token"], "password": "view-this-shoot"}))
    album = check(guest.get(path + "/files"))
    assert album["canSelect"] and album["canComment"]
    image, = album["files"]
    assert image["thumbUrl"].startswith(origin + "/lumio-media/t/")
    thumbnail = guest.get(image["thumbUrl"])
    assert thumbnail.ok and thumbnail.headers["content-type"].startswith("image/")
    assert len(thumbnail.body()) > 1000
    file_id = image["id"]
    if install:
        check(guest.put(f"{path}/files/{file_id}/selection", data={"liked": True, "rating": 5}))
        check(api.post(f"{base}/account/password", data={"currentPassword": initial, "newPassword": changed}))
    else:
        assert album["mySelections"][file_id]["rating"] == 5
        assert album["mySelections"][file_id]["liked"] is True
    print("Verified private proofing and image retrieval", flush=True)
    browser.close()
