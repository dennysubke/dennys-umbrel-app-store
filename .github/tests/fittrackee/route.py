"""Run inside the installed image with synthetic GPX data and an offline map tile."""

import json
import sys
from io import BytesIO
from unittest.mock import patch

from PIL import Image
from staticmap3 import StaticMap
from fittrackee import create_app

base = "https://localhost"
client = create_app().test_client()
login = client.post("/api/auth/login", base_url=base, json={
    "email": "runner@example.invalid", "password": sys.stdin.readline().strip(),
})
assert login.status_code == 200
points = "".join(
    f'<trkpt lat="{53 + i / 10000:.5f}" lon="{8 + i / 5000:.5f}">'
    f'<ele>{10 + i}</ele><time>2026-04-05T07:{i:02d}:00Z</time></trkpt>'
    for i in range(20)
)
gpx = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<gpx version="1.1" creator="Umbrel CI" xmlns="http://www.topografix.com/GPX/1/1">'
    f'<trk><name>Test route</name><trkseg>{points}</trkseg></trk></gpx>'
).encode()

# Only the external raster tile download is replaced. FitTrackee parses the GPX,
# draws the route preview, stores the file and calculates geometry in PostGIS.
tile = BytesIO()
Image.new("RGB", (256, 256), "white").save(tile, "PNG")
with patch.object(StaticMap, "get", return_value=(200, tile.getvalue())) as tiles:
    response = client.post("/api/workouts", base_url=base, data={
        "file": (BytesIO(gpx), "test.gpx"),
        "data": json.dumps({"sport_id": 3, "title": "Test route"}),
    }, headers={"X-CSRF-TOKEN": client.get_cookie("csrf_access_token").value})
assert response.status_code == 201 and tiles.called, response.status_code
route, = response.json["data"]["workouts"]
assert route["distance"] > 0 and route["map_visibility"] == "private"
assert client.get("/api/workouts/heatmap?zoom=15", base_url=base).json["data"]["cells"]
print("Verified GPX import, map preview and PostGIS heatmap with offline tiles")
