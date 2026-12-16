"""Activate the first administrator on a disposable HTTPS instance."""
from pathlib import Path
import re
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

domain, phase, fixture = sys.argv[1:]
origin = f"https://{domain}:18479"
password, code = sys.stdin.read().split()
setup = "/umbrel-setup"
email = "robin@example.org"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    assert client.get(setup, max_redirects=0).status == 302
    assert client.get("/healthcheck/status.json").json()["body"] == "OK"
    assert client.get("/users/register", max_redirects=0).status == 404
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": password},
                       headers={"Origin": f"https://{domain}"}).ok

    def submit(address=email, key=code, source=origin):
        return client.post(setup, form={"email": address, "first": "Robin", "last": "Example", "code": key},
                           headers={"Origin": source}, max_redirects=0)

    if phase == "install":
        print("Checking the setup code, form origin and first-use page")
        assert submit(key="incorrect").status == 403
        assert submit(source="https://example.invalid").status == 403
        page = context.new_page()
        response = page.goto(setup)
        assert response.ok, response.status
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        assert code not in page.content()
        for name, value in (("first", "Robin"), ("last", "Example"), ("email", email), ("code", code)):
            page.fill(f'input[name="{name}"]', value)
        with page.expect_response(lambda r: r.url == origin + setup and r.request.method == "POST") as submitted:
            page.locator("button").click()
        assert submitted.value.status == 303, submitted.value.status
        location = submitted.value.headers["location"]
        assert re.fullmatch(r"/setup/start/[a-f0-9-]{36}/[a-f0-9-]{36}", location)
        assert page.url.startswith(origin + "/setup/")
        assert submit(address="other@example.org").status == 409
        assert submit().headers["location"] == location
        print("Verified local URL, same-user resume and second account rejection")
        pending = client.get(location + ".json")
        assert pending.ok, pending.status
        assert pending.json()["body"]["user"]["username"] == email
        uid, token = location.split("/")[-2:]
        data = {"authentication_token": {"token": token},
                "gpgkey": {"armored_key": (Path(fixture) / "public.asc").read_text()},
                "user": {"locale": "en-US"}}
        result = client.post(f"/setup/complete/{uid}.json", data=data, headers={"Origin": origin})
        assert result.ok, result.status
        print("Activated the account with the Passbolt setup API")
    for result in (client.get(setup, max_redirects=0), submit(address="other@example.org")):
        assert result.status == 303 and result.headers["location"] == "/"
    page = context.new_page()
    assert page.goto("/", wait_until="domcontentloaded").ok
    assert urlparse(page.url).netloc == f"{domain}:18479"
    browser.close()
