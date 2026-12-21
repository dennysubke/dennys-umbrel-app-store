"""Verify the installation through the real Umbrel proxy and Chromium."""
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


domain, phase, directory = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53847"
owner, password = sys.stdin.read().splitlines()
fixture = Path(directory)
expect.set_options(timeout=35000)


def checked(response):
    assert response.ok, (response.url, response.status)
    return response


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for route in ["/", "/api/exercises/all", "/api/auth/get-session"]:
        res = api.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    checked(api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_load_state("load")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.get_by_text("Dumbbell", exact=True).first).to_be_visible()
    page.wait_for_function("""() => [...document.querySelectorAll("h3")].some(
        heading => heading.textContent === "Dumbbell" &&
        Object.keys(heading).some(key => key.startsWith("__reactFiber")))""")
    page.get_by_text("Dumbbell", exact=True).first.click()
    page.get_by_role("button", name="Continue", exact=True).first.click()
    expect(page.locator("#muscle-illustration")).to_be_visible()
    # Chest selection uses the real SVG control and a Next server action.
    page.locator("#muscle-illustration g.cursor-pointer").nth(2).dispatch_event("click")
    page.get_by_role("button", name="Continue", exact=True).first.click()
    expect(page.get_by_text("Shuffle", exact=True).first).to_be_visible()
    page.locator("img[src*='equipment']").first.locator("..").click()
    expect(page.locator("video")).to_be_visible()
    assert checked(api.get("/images/workout-rest.mp4", headers={"Range":"bytes=0-63"})).headers["content-type"].startswith("video/mp4")
    print("Verified HTTPS, Umbrel login, workout builder and local timer")
    assert checked(api.get("/api/exercises/all?limit=1")).json()["pagination"]["totalCount"] == 897
    exercises = checked(api.get("/api/exercises/all?muscle=CHEST&equipment=DUMBBELL")).json()["data"]
    assert exercises
    headers = {"Origin": origin}
    account = {"email": "training@example.com", "password": password}
    if phase == "install":
        checked(api.post("/api/auth/signup", data=dict(account, firstName="Test", lastName="Athlete"), headers=headers))
    checked(api.post("/api/auth/sign-in/email", data=account, headers=headers))
    user = checked(api.get("/api/auth/get-session")).json()["user"]
    assert user["email"] == account["email"]
    if phase == "install":
        workout = {
            "id": "test-training", "userId": user["id"], "status": "completed", "muscles": ["CHEST"],
            "startedAt": "2026-01-03T08:00:00Z", "endedAt": "2026-01-03T08:20:00Z",
            "exercises": [{"id": exercises[0]["id"], "order": 0, "sets": [{
                "id": "test-set", "setIndex": 0, "types": ["WEIGHT", "REPS"],
                "valuesInt": [20, 12], "units": ["kg"], "completed": True,
            }]}],
        }
        checked(api.post("/api/workout-sessions/sync", data={"session": workout}, headers=headers))
        (fixture / "owner-id").write_text(user["id"])
    assert (fixture / "owner-id").read_text() == user["id"]
    saved = checked(api.get("/api/workout-sessions/user/" + user["id"])).json()
    assert len(saved) == 1 and saved[0]["id"] == "test-training"
    assert saved[0]["exercises"][0]["sets"][0]["valuesInt"] == [20, 12]
    print("Verified local login, catalog, 20 kg and 12 reps after", phase)
    browser.close()
