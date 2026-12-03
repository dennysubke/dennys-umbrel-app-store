import os
import secrets
import subprocess
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def passkey(page, operation):
    return page.evaluate(
        """async operation => {
          async function post(path, body) {
            const response = await fetch('/api/' + operation + '/' + path, {
              method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
            });
            if (!response.ok) throw new Error(operation + '/' + path + ' failed: ' + response.status);
            return response.json();
          }
          const registering = operation === 'register';
          const {cid, options} = await post('options', registering ? {name: 'Gym Owner'} : {});
          const publicKey = registering ? PublicKeyCredential.parseCreationOptionsFromJSON(options)
                                        : PublicKeyCredential.parseRequestOptionsFromJSON(options);
          const credential = registering ? await navigator.credentials.create({publicKey})
                                         : await navigator.credentials.get({publicKey});
          return (await post('verify', {cid, credential: credential.toJSON()})).user;
        }""",
        operation,
    )


def check(browser, origin, restart):
    owner = browser.new_context(ignore_https_errors=True, locale="en-US")
    page = owner.new_page()
    cdp = owner.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
        "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
        "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True,
    }})
    home = page.goto(origin)
    assert home.ok and page.url.startswith(origin)
    expect(page.locator("#root")).not_to_be_empty()
    assert "opengym" in page.title().lower()
    assert passkey(page, "register")["admin"] is True

    session = owner.request
    entry = {"id": "test-session", "name": "Pull day", "d": "2026-11-30"}
    saved = session.put(origin + "/api/data", headers={"Origin": origin},
                        data={"state": {"workouts": [entry]}, "baseRev": 0})
    assert saved.ok and saved.json()["ok"]

    other = browser.new_context(ignore_https_errors=True)
    identity = {"name": "Gym Member", "password": secrets.token_urlsafe(24)}
    def password(action):
        response = other.request.post(origin + "/api/" + action + "/password",
                                      headers={"Origin": origin}, data=identity)
        assert response.ok, f"Password {action} returned {response.status}"
        return response.json()["user"]

    assert password("register")["admin"] is False
    assert other.request.get(origin + "/api/data").json()["state"] is None
    restart()
    assert session.get(origin + "/api/me").json()["user"]["name"] == "Gym Owner"
    owner.clear_cookies()
    assert passkey(page, "login")["name"] == "Gym Owner"
    assert session.get(origin + "/api/data").json()["state"]["workouts"] == [entry]
    other.clear_cookies()
    assert password("login")["name"] == "Gym Member"
    assert other.request.get(origin + "/api/data").json()["state"] is None
    owner.close()
    other.close()


if __name__ == "__main__":
    origin = (Path(os.environ["RUNNER_TEMP"]) / "opengym-test/origin").read_text().strip()
    def restart():
        subprocess.run(["bash", ".github/tests/opengym/host.sh", "restart"], check=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        check(browser, origin, restart)
        browser.close()
