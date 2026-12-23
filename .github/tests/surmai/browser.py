"""Use only synthetic travel data on a fresh instance of Surmai."""
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, views = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28423"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
email = "admin@surmai.local"
title = "Ten days in Portugal"
ticket = b"Lisbon to Porto | Two seats | Coach 4"
expect.set_options(timeout=35000)


def enter(page, api):
    for path in ("/", "/_/", "/site-settings.json", "/api/collections/trips/records", "/api/files/"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Surmai", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    info = api.get("/site-settings.json").json()
    assert not info["demoMode"] and info["version"]["tag"] == "v0.6.6"
    hidden = api.get("/api/collections/trips/records")
    assert hidden.status in (400, 401, 403) or (hidden.ok and hidden.json()["items"] == [])
    page.get_by_test_id("email").fill(email)
    page.locator('input[name="password"]').fill(admin)
    with page.expect_response("**/impersonate") as user, page.expect_response(
        "**/api/collections/_superusers/auth-with-password"
    ) as root:
        page.locator('button[name="loginBtn"]').click()
    assert user.value.ok and root.value.ok
    page.wait_for_url(origin + "/")
    account = user.value.json()
    assert account["record"]["email"] == email
    return account["record"]["id"], {"Authorization": account["token"]}, {"Authorization": root.value.json()["token"]}


def seed(api, uid, auth, privileged):
    loaded = api.post("/api/surmai/settings/datasets", headers=privileged, data={"name": "airlines"}, timeout=90000)
    assert loaded.ok and loaded.json()["count"] > 10, loaded.status

    def add(collection, **fields):
        response = api.post(f"/api/collections/{collection}/records", headers=auth, data=fields)
        assert response.ok, (collection, response.status, list(response.json().get("data", {})))
        return response.json()["id"]

    def at(day, hour=0):
        return f"{date.today() + timedelta(days=day + 23)} {hour:02d}:00:00.000Z"

    def cover(record, city):
        image = Path(__file__).with_name("covers") / (city + ".webp")
        payload = {"name": image.name, "mimeType": "image/webp", "buffer": image.read_bytes()}
        response = api.patch(f"/api/collections/trips/records/{record}", headers=auth,
                             multipart={"coverImage": payload})
        assert response.ok and response.json()["coverImage"], (city, response.status)

    lisbon = {"id": "lisbon", "name": "Lisbon", "countryName": "Portugal", "timezone": "Europe/Lisbon"}
    porto = dict(lisbon, id="porto", name="Porto")
    trip = add("trips", name=title, description="From Lisbon to the Douro Valley", ownerId=uid,
               startDate=at(0), endDate=at(9), destinations=[lisbon, porto],
               participants=[{"name": "Maya"}, {"name": "Leo"}], budget={"currency": "EUR", "value": 2400})
    cover(trip, "porto")
    for day, name, city, country, zone, key in [
        (72, "Cherry blossoms in Kyoto", "Kyoto", "Japan", "Asia/Tokyo", "kyoto"),
        (156, "Hiking the Dolomites", "Cortina", "Italy", "Europe/Rome", "cortina"),
        (299, "Northern lights in Norway", "Tromsø", "Norway", "Europe/Oslo", "tromso"),
    ]:
        destination = {"id": key, "name": city, "countryName": country, "timezone": zone}
        record = add("trips", name=name, ownerId=uid, startDate=at(day), endDate=at(day + 6),
                     description=country, destinations=[destination], participants=[{"name": "Maya"}])
        cover(record, key)
    add("transportations", trip=trip, type="train", origin="Lisbon Santa Apolónia", destination="Porto Campanhã",
        departureTime=at(0, 9), arrivalTime=at(0, 12), metadata={"provider": "Alfa Pendular"})
    for day, hour, name, address in [(0, 14, "Ribeira walking tour", "Praça da Ribeira, Porto"),
                                     (0, 18, "Sunset on the Douro", "Vila Nova de Gaia"),
                                     (1, 10, "São Bento tile tour", "Praça de Almeida Garrett"),
                                     (1, 13, "Lunch at Mercado do Bolhão", "Rua Formosa, Porto")]:
        add("activities", trip=trip, name=name, address=address, startDate=at(day, hour),
            endDate=at(day, hour + 1), metadata={"place": porto})
    for name, value, category in [("Riverside apartment", 720, "lodging"), ("Train to Porto", 96, "transportation"),
                                   ("Douro river cruise", 84, "activities"), ("Dinner in Ribeira", 60, "food")]:
        add("trip_expenses", name=name, cost={"value": value, "currency": "EUR"}, category=category,
            trip=trip, occurredOn=at(0))
    upload = api.post("/api/collections/trip_attachments/records", headers=auth, multipart={
        "trip": trip, "name": "Train reservation", "file": {
            "name": "reservation.txt", "mimeType": "text/plain", "buffer": ticket,
        },
    })
    assert upload.ok, upload.status


def capture(page, name):
    if phase == "restart":
        page.evaluate("document.fonts.ready.then(() => true)")
        page.screenshot(path=Path(views) / f"{name}.png", animations="disabled")


def verify(page, api, auth):
    def records(collection):
        response = api.get(f"/api/collections/{collection}/records", headers=auth)
        assert response.ok, (collection, response.status)
        return response.json()["items"]

    trips = records("trips")
    assert len(trips) == 4 and len(records("airlines")) > 10
    trip, = [item for item in trips if item["name"] == title]
    assert len(records("activities")) == 4 and len(records("trip_expenses")) == 4
    doc, = records("trip_attachments")
    path = f"/api/files/trip_attachments/{doc['id']}/{doc['file']}"
    assert api.get(path, headers=auth).body() == ticket
    print(phase, "verified trip, expenses, airline import and downloaded attachment")
    page.goto("/", wait_until="domcontentloaded")
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
    covers = page.get_by_alt_text("Cover Image", exact=True)
    expect(covers).to_have_count(4)
    widths = covers.evaluate_all(
        "images => Promise.all(images.map(async img => {await img.decode(); return img.naturalWidth}))"
    )
    assert all(width >= 300 for width in widths)
    print(phase, "verified all four trip cover thumbnails")
    capture(page, "home")
    page.goto("/trips/" + trip["id"], wait_until="domcontentloaded")
    expect(page.get_by_text(re.compile("Available offline")).first).to_be_visible()
    page.get_by_role("tab", name="Itinerary").click()
    expect(page.get_by_text("Ribeira walking tour", exact=False).first).to_be_visible()
    capture(page, "itinerary")
    page.get_by_role("tab", name="Expenses").click()
    expect(page.get_by_text("Budget Overview")).to_be_visible()
    expect(page.get_by_text("Riverside apartment", exact=False).first).to_be_visible()
    expect(page.get_by_text("40%", exact=True).first).to_be_visible()
    capture(page, "expenses")
    print(phase, "verified offline readiness, itinerary and budget totals")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC",
                                  viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    api = context.request
    uid, auth, privileged = enter(page, api)
    print(phase, "verified Umbrel access, HTTPS and Surmai administrator login")
    if phase == "install":
        seed(api, uid, auth, privileged)
    verify(page, api, auth)
    browser.close()
