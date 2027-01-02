"""Use a disposable administrator and an empty scene with no real devices."""
import sys
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    secret = sys.stdin.readline().strip()
    assert secret
    page.goto("/")
    form = page.locator('form[name="login-form"]')
    form.locator("#username").fill("admin")
    form.locator("#password").fill(secret)
    form.locator('button[type="submit"]').click()
    expect(form).to_be_hidden()

    def command(cmd, **params):
        response = page.request.get("/json.htm", params={"type": "command", "param": cmd, **params})
        assert response.ok, response.status
        reply = response.json()
        assert reply["status"] == "OK"
        return reply

    assert version in command("getversion")["version"]
    name = "Harbour lights"
    if phase == "install":
        command("addscene", name=name, scenetype="0")
    scenes = command("getscenes", plan="0")["result"]
    found = [s for s in scenes if s["Name"] == name]
    assert len(found) == 1 and found[0]["Type"] == "Scene"
    print(f"{phase}: scene and Domoticz version verified")
