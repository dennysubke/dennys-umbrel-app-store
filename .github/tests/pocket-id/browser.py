"""Test the Umbrel HTTPS gateway, then use a passkey from before the restart."""

import base64
import hashlib
import json
from pathlib import Path
import secrets
import sys
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import sync_playwright


domain, phase, folder = sys.argv[1:]
origin = f"https://{domain}:1411"
callback = origin + "/ci/callback"
fixture = Path(folder) / "pocket-id-fixture.json"
owner_password = sys.stdin.read().strip()


def enroll():
    assert api.get("/", max_redirects=0).headers["location"].endswith("/signup/setup")
    assert api.post(f"https://{domain}/trpc/user.login", data={"password": owner_password},
                    headers={"Origin": f"https://{domain}"}).ok
    page.goto("/")
    page.wait_for_url("**/signup/setup")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.get_by_label("Username").fill("alex")
    page.get_by_label("Email").fill("alex@example.com")
    page.get_by_role("button", name="Create admin account").click()
    page.get_by_role("button", name="Continue", exact=True).click()
    page.get_by_role("button", name="Add passkey", exact=True).click()
    page.wait_for_url("**/settings/account*")
    assert api.get("/api/users/me").json()["isAdmin"]
    assert api.get("/api/signup/setup").status == 404
    credentials = cdp.send("WebAuthn.getCredentials", {"authenticatorId": authenticator})["credentials"]
    assert len(credentials) == 1 and credentials[0]["rpId"] == domain
    response = api.post("/api/admin/clients", headers={"Origin": origin}, data={
        "name": "Example Photos", "id": "photos", "callbackURLs": [callback],
        "isPublic": True, "pkceEnabled": True,
    })
    assert response.status == 201
    # The disposable runner keeps its virtual authenticator private, outside the checkout.
    fixture.write_text(json.dumps({"credential": credentials[0], "keys": keys}))
    print("Verified owner-only setup and passkey registration")


def authorize():
    saved = json.loads(fixture.read_text())
    fixture.unlink()
    assert saved["keys"] == keys
    cdp.send("WebAuthn.addCredential", {
        "authenticatorId": authenticator, "credential": saved["credential"],
    })
    # No Umbrel login or Pocket ID cookies in this fresh browser.
    page.goto("/login")
    page.evaluate("localStorage.setItem('keep-signed-in', 'true')")
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(24)
    query = urlencode({
        "response_type": "code", "client_id": "photos", "redirect_uri": callback,
        "scope": "openid profile email", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256",
    })
    page.goto(discovery["authorization_endpoint"] + "?" + query)
    page.get_by_role("button", name="Sign in with passkey").click()
    with page.expect_request(lambda request: request.url.startswith(callback + "?")) as request:
        page.get_by_role("button", name="Continue to Example Photos").click()
    result = parse_qs(urlsplit(request.value.url).query)
    assert result["state"] == [state]
    token = api.post(discovery["token_endpoint"], form={
        "grant_type": "authorization_code", "code": result["code"][0], "client_id": "photos",
        "redirect_uri": callback, "code_verifier": verifier,
    })
    assert token.ok and token.json()["id_token"]
    info = api.get(discovery["userinfo_endpoint"], headers={
        "Authorization": "Bearer " + token.json()["access_token"],
    })
    assert info.ok and info.json()["preferred_username"] == "alex"
    print("Verified persisted signing keys, passwordless OIDC, PKCE and user info")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ["/signup/setup", "/api/signup/setup"]:
        assert api.get(path, max_redirects=0).status == 302
    assert api.post("/api/signup/setup", data={}, max_redirects=0).status == 302
    discovery = api.get("/.well-known/openid-configuration").json()
    assert discovery["issuer"] == origin
    for endpoint in ("jwks_uri", "authorization_endpoint", "token_endpoint", "userinfo_endpoint"):
        assert discovery[endpoint].startswith(origin + "/")
    keys = sorted(k["kid"] for k in api.get(discovery["jwks_uri"]).json()["keys"])
    assert keys
    page = context.new_page()
    cdp = context.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    authenticator = cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
        "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
        "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True,
    }})["authenticatorId"]
    if phase == "install":
        enroll()
    else:
        authorize()
    browser.close()
