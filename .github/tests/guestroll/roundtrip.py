"""Exercise a disposable Guestroll instance through Umbrel’s HTTPS proxy."""
from io import BytesIO
from pathlib import Path
import json
import sys
import zipfile

from PIL import Image
import requests
import zxingcpp

origin, phase, folder = sys.argv[1:]
work = Path(folder)
password = (work / "admin").read_text().strip()


def browser():
    session = requests.Session()
    session.trust_env = False
    session.verify = str(work / "ca.crt")
    session.headers["Origin"] = origin
    return session


def call(session, path, status=200, **kwargs):
    response = session.request("POST" if kwargs else "GET", origin + path, timeout=30, **kwargs)
    assert response.status_code == status, (path, response.status_code)
    return response


admin, guest = browser(), browser()
assert call(guest, "/api/health").json()["status"] == "ok"
call(guest, "/api/admin/events", 401)
login = call(admin, "/api/admin/login", json={"email": "admin", "password": password})
assert login.json()["ok"] and any(c.secure for c in admin.cookies)

if phase == "install":
    event = call(admin, "/api/admin/events", 201, json={"name": "Summer party"}).json()["event"]
    (work / "event").write_text(event["id"])
else:
    event = call(admin, "/api/admin/events").json()["events"][0]
    assert event["id"] == (work / "event").read_text()

route = "/api/admin/events/" + event["id"]
qr = call(admin, route + "/qr?size=512")
link = zxingcpp.read_barcode(Image.open(BytesIO(qr.content)).convert("RGB")).text
target = "https://photos.example.org" if phase == "custom" else origin
assert link == target + "/e/" + event["slug"], (link, target)
print(f"Verified the QR code for {target} ({phase})")

api = "/api/e/" + event["slug"]
if phase == "install":
    assert "Summer party" in call(guest, "/e/" + event["slug"]).text
    call(guest, api + "/join", json={})
    assert any(c.secure for c in guest.cookies)
    photo = BytesIO()
    Image.new("RGB", (800, 600), "#ffc72c").save(photo, format="JPEG")
    call(guest, api + "/photos", 201, files={"photo": ("party.jpg", photo.getvalue(), "image/jpeg")})
    assert len(call(guest, api + "/photos").json()["photos"]) == 1
    stranger = browser()
    call(stranger, api + "/photos", 403)
    call(stranger, api + "/join", json={})
    assert not call(stranger, api + "/photos").json()["photos"]
call(guest, route + "/archive", 401)
with zipfile.ZipFile(BytesIO(call(admin, route + "/archive").content)) as archive:
    assert archive.testzip() is None
    photos = [p for p in archive.namelist() if p.lower().endswith((".jpg", ".jpeg"))]
    assert len(photos) == 1, archive.namelist()
    assert Image.open(BytesIO(archive.read(photos[0]))).size == (800, 600)
print(f"Verified access controls and photo in the host archive ({phase})")
