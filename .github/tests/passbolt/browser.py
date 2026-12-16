"""Activate the first administrator on a disposable HTTPS instance."""
from pathlib import Path
import re
import sys
import subprocess
from urllib.parse import unquote_plus, urlparse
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

    # Sign in like a separate team member, without the Umbrel login cookies.
    vault = browser.new_context(base_url=origin, locale="en-US")
    api = vault.request
    server = api.get("/auth/verify.json").json()["body"]
    assert re.fullmatch("[0-9A-Fa-f]{40}", server["fingerprint"])
    assert not api.get("/auth/is-authenticated.json").ok

    def gpg(*args, payload=None):
        return subprocess.run(["gpg", "--batch", "--quiet", *args], input=payload, text=True,
                              check=True, capture_output=True).stdout

    gpg("--import", payload=server["keydata"])
    fpr = next(row.split(":")[9] for row in gpg("--with-colons", "--list-secret-keys", email).splitlines()
               if row.startswith("fpr:"))

    def login(**fields):
        return api.post("/auth/login.json", headers={"Origin": origin},
                        data={"data": {"gpg_auth": {"keyid": fpr, **fields}}}, max_redirects=0)

    challenge = login()
    assert challenge.headers.get("x-gpgauth-progress") == "stage1", challenge.status
    message = unquote_plus(challenge.headers["x-gpgauth-user-auth-token"].replace("\\", ""))
    signed = subprocess.run(["gpg", "--batch", "--status-fd", "2", "--decrypt"], text=True,
                            input=message, check=True, capture_output=True)
    assert "[GNUPG:] VALIDSIG " + server["fingerprint"].upper() in signed.stderr
    result = login(user_token_result=signed.stdout.strip())
    assert result.headers.get("x-gpgauth-authenticated") == "true", result.status
    assert api.get("/auth/is-authenticated.json").ok
    assert api.get("/resources.json").json()["header"]["status"] == "success"
    assert any(c["name"] == "passbolt_session" and c["secure"] and c["httpOnly"] for c in vault.cookies())
    print("Verified the server signature, client login and authenticated vault access after", phase)
    browser.close()
