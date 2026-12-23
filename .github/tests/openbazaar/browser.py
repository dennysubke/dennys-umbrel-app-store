"""Use only ephemeral credentials and the bundled test catalog. No orders or payments."""
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, = sys.argv[1:]
base = "https://" + domain
origin = base + ":8790"
owner = sys.stdin.readline().strip()
expect.set_options(timeout=30000)


def check_gateway(api):
    for path in ("/", "/remote/hello", "/remote/devices", "/public/store"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    guest = api.post("/web/passkey/claim", data={}, headers={"Origin": origin}, max_redirects=0)
    assert guest.status in (401, 403) or (
        guest.status in (301, 302, 303, 307, 308) and "/app-auth" in guest.headers["location"]
    )
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok


def setup_wallet(page):
    # The disposable node's test wallet stays local to the job. No screenshots,
    # traces, recovery words or credentials are collected as artifacts.
    password = secrets.token_urlsafe(27)
    page.get_by_label("Wallet passphrase", exact=True).fill(password)
    page.get_by_label("Repeat passphrase", exact=True).fill(password)
    page.get_by_role("button", name="Set passphrase", exact=True).click()
    written = page.get_by_role("button", name="I wrote it down")
    written.wait_for()
    words = page.locator("ol.ob-backup-phrase li").all_text_contents()
    written.click()
    prompts = page.locator("form.ob-wallet-lock label")
    prompts.first.wait_for()
    for prompt in prompts.all():
        position = int(prompt.inner_text().split()[-1])
        prompt.locator("input").fill(words[position - 1])
    page.get_by_role("button", name="Confirm backup").click()
    page.get_by_text("Start shopping", exact=True).click()


def inspect_catalog(page):
    view = page.get_by_role("button", name="View Stoneware mug", exact=True).first
    view.click()
    expect(page.get_by_role("heading", name="Stoneware mug", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Add to bag", exact=True)).to_be_visible()
    page.get_by_role("button", name="Settings", exact=True).first.click()
    page.get_by_role("button", name="Home node", exact=True).first.click()
    expect(page.get_by_role("button", name="Pair a new device", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="Passkeys", exact=True)).to_be_visible()


# Keep a single virtual authenticator in memory. Start a fresh browser session
# after the node restarts to exercise passkey sign-in without a cached session.
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1500, "height": 900})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    page.set_default_timeout(45000)
    cdp = context.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
        "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
        "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True,
    }})
    api = context.request
    for phase in ("install", "restart"):
        subprocess.run(["bash", Path(__file__).with_name("services.sh"), phase], check=True)
        check_gateway(api)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open OpenBazaar").click()
            page.wait_for_url(origin + "/**")
        page.get_by_role("button", name="Sign in", exact=True).click()
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        hello = api.get("/remote/hello").json()
        assert hello["service"] == "openbazaar-home-node"
        assert api.get("/remote/hello", headers={"Origin": "https://other.invalid"}).status == 403
        assert hello["claimable"] == (phase == "install")
        assert hello["passkeys"] == (phase == "restart")
        if phase == "install":
            identity = hello["nodeId"]
            page.get_by_role("button", name="Create a passkey", exact=True).click()
            setup_wallet(page)
        else:
            assert hello["nodeId"] == identity
            page.get_by_role("button", name="Sign in with a passkey", exact=True).click()
        inspect_catalog(page)
        print(phase, "Verified HTTPS, passkey access, test catalog and device controls")
        page.evaluate("localStorage.clear()")
        page.goto("about:blank")
        context.clear_cookies()
    browser.close()
