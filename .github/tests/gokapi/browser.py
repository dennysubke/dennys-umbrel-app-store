"""Use independent Umbrel owner and guest sessions against the installed package."""
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53842"
owner_password, app_password, share_password = sys.stdin.read().splitlines()
link_file = Path(fixture) / "share"
payload = b"Umbrel file sharing test\n" * 250
request_name = "Trip photos"
guest_file = "Postcard.txt"
expect.set_options(timeout=25000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    owner = browser.new_context(base_url=origin)
    guest = browser.new_context(base_url=origin)
    for route in ["/admin", "/login", "/setup/start", "/filerequests", "/api/files", "/users", "/logs"]:
        res = guest.request.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    assert owner.request.post(base + "/trpc/user.login", data={"password": owner_password},
                              headers={"Origin": base}).ok
    page = owner.new_page()
    page.goto("/admin", wait_until="domcontentloaded")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(app_password)
    page.locator("#submitbutton").click()
    expect(page.locator("#uploaddropzone")).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    print("Signed in through Umbrel and Gokapi after", stage)

    if stage == "install":
        page.locator("#allowedDownloads").fill("1")
        page.locator("#expiryDays").fill("2")
        page.locator("#enablePassword").check()
        page.locator("#password").fill(share_password)
        page.locator("input[type=file]").first.set_input_files(
            {"name": "Itinerary.txt", "mimeType": "text/plain", "buffer": payload})
        expect(page.locator("#downloadtable")).to_contain_text("Itinerary.txt")
        page.reload()
        link = page.locator('#downloadtable a[id^="url-href-"]').get_attribute("href")
        assert link.startswith(origin + "/d?id=") and len(link.split("id=")[1]) == 24
        link_file.write_text(link)
        print("Created a password-protected single-use link")
    else:
        link = link_file.read_text()
        expect(page.locator("#downloadtable")).to_contain_text("Itinerary.txt")

    public = guest.new_page()
    public.goto(link)
    expect(public.locator("#passwordFile")).to_be_visible()
    expect(public.locator("body")).not_to_contain_text("Itinerary.txt")
    assert public.locator(".card").first.evaluate("(e) => getComputedStyle(e).display") == "flex"
    direct = guest.request.get("/downloadFile?" + urlsplit(link).query, max_redirects=0)
    assert direct.body() != payload
    if stage == "install":
        page.goto("/filerequests")
        page.locator("#button-newfr").click()
        page.locator("#mFriendlyName").fill(request_name)
        page.locator("#mc_maxfiles").check()
        page.locator("#mi_maxfiles").fill("1")
        page.locator("#mc_maxsize").check()
        page.locator("#mi_maxsize").fill("5")
        page.locator("#mNotes").fill("Add one file")
        page.locator("#b_fr_save").click()
        request = page.get_by_role("link", name=request_name).get_attribute("href")
        assert request.startswith(origin + "/publicUpload?id=") and "&key=" in request
        public.goto(request)
        expect(public.locator("body")).to_contain_text("Add one file")
        public.locator("#fileInput").set_input_files(
            {"name": guest_file, "mimeType": "text/plain", "buffer": b"Greetings from the coast!"})
        public.locator("#uploadbutton").click()
        expect(public.locator("#allUploadedModal")).to_be_visible()
        print("Guest uploaded one file through the request link without an Umbrel account")
    else:
        public.locator("#passwordFile").fill(share_password)
        public.get_by_role("button", name="Continue").click()
        expect(public.locator("#filename")).to_have_text("Itinerary.txt")
        with public.expect_download() as downloaded:
            public.locator("#buttondiv button").click()
        assert downloaded.value.path().read_bytes() == payload
        public.goto(link)
        expect(public.locator("body")).to_contain_text("File not found")
        print("Verified the downloaded bytes and expiry after one download")

    page.goto("/filerequests")
    expect(page.get_by_role("link", name=request_name)).to_be_visible()
    expect(page.locator("#filerequesttable")).to_contain_text(guest_file)
    print("Found the guest file in the owner's request after", stage)
    browser.close()
