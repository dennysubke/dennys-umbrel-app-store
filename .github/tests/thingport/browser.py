import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

origin = "http://umbrel.local:3846"
email = "workshop@example.test"
password = "Disposable-Thingport-Test"
title = "Umbrel calibration triangle"
model = b"""solid calibration
facet normal 0 0 1
 outer loop
  vertex 0 0 0
  vertex 20 0 0
  vertex 0 20 0
 endloop
endfacet
endsolid calibration
"""
phase = sys.argv[1]
state = Path(os.environ["RUNNER_TEMP"])


def verify_library(page, headers):
    print_id = (state / "thingport-check.id").read_text()
    details = page.request.get(f"{origin}/api/print/{print_id}", headers=headers)
    assert details.ok and details.json()["title"] == title, details.status
    url = origin + "/api" + details.json()["plates"][0]["url"]
    assert page.request.get(url).status in (401, 403)
    assert page.request.get(url, headers=headers).body() == model
    page.goto(f"{origin}/models/{print_id}")
    page.get_by_text(title, exact=True).first.wait_for()


with sync_playwright() as driver:
    browser = driver.chromium.launch()
    page = browser.new_page(locale="en-US")
    page.set_default_timeout(45000)
    page.goto(origin)
    if phase == "create":
        page.get_by_role("tab", name="Register").click()
        page.locator('input[autocomplete="name"]').fill("Workshop")
        page.locator('input[type="email"]').fill(email)
        passwords = page.locator('input[type="password"]')
        passwords.nth(0).fill(password)
        passwords.nth(1).fill(password)
        endpoint, button = "register", "Create Account"
    else:
        page.locator('input[type="email"]').fill(email)
        page.locator('input[type="password"]').fill(password)
        endpoint, button = "login", "Sign in"
    with page.expect_response(lambda r: r.url == f"{origin}/api/{endpoint}" and r.request.method == "POST") as received:
        page.get_by_role("button", name=button, exact=True).click()
    response = received.value
    assert response.ok, response.status
    session = response.json()
    assert session["user"]["role"].lower() == "admin"
    headers = {"Authorization": "Bearer " + session["token"]}
    if phase == "create":
        upload = page.request.post(origin + "/api/upload", headers=headers, multipart={
            "title": title, "files": {"name": "calibration.stl", "mimeType": "application/octet-stream", "buffer": model},
        })
        assert upload.ok, upload.status
        (state / "thingport-check.id").write_text(upload.json()["prints"][0]["id"])
        (state / "thingport-check.stl").write_bytes(model)
    if phase in ("consume", "reopen"):
        for attempt in range(60):
            records = page.request.get(origin + "/api/prints", headers=headers).json()
            if any(plate["filename"] == "folder-check.stl" for item in records for plate in item["plates"]):
                break
            time.sleep(2)
        else:
            raise AssertionError("The model from the watched folder is missing")
    verify_library(page, headers)
    browser.close()
    print(f"Thingport {phase} passed")
