"""Use the installed HTTPS route and an isolated browser session for each phase."""
import json
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright


domain, phase, fixture = sys.argv[1:]
origin = f"https://{domain}:18478"
owner_password, app_password, code = sys.stdin.read().split()
account = {"email": "owner@example.org", "passwort": app_password}
record = Path(fixture) / "record.txt"


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/konto/status", "/api/werkbank/eingangsordner"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": owner_password},
                       headers={"Origin": f"https://{domain}"}).ok

    def request(path, data=None, setup=False):
        headers = {"Origin": origin, "x-dms": "1"}
        if setup:
            headers["x-einrichtungscode"] = code
        response = client.fetch("/api/" + path, method="GET" if data is None else "POST",
                                data=data, headers=headers, timeout=60000, max_redirects=0)
        assert response.ok, (path, response.status)
        return response.json()

    assert request("gesundheit")["ok"]
    status = request("konto/status")
    inbox = "werkbank/eingangsordner"
    if phase == "setup":
        assert status["einrichtungNoetig"] and status["einrichtung"]["code"]
        assert status["einrichtung"]["phase"] == "konto"
        page = context.new_page()
        assert page.goto("/", wait_until="domcontentloaded").ok
        page.wait_for_function("() => document.body.innerText.length > 50 && document.querySelector('button')")
        assert page.evaluate("window.isSecureContext")
        page.set_content("<h1>Umbrel scanner test</h1><p>Invoice 2487</p>")
        page.pdf(path=Path(fixture) / "scan.pdf")
        page.close()
        assert client.post("/api/einrichtung/code", data={}, headers={"x-dms": "1", "Origin": origin}).status == 403
        assert request("einrichtung/code", {}, setup=True)["ok"]
        request("konto/einrichten", {**account, "mandant": "Umbrel", "name": "Owner", "sprache": "en"}, setup=True)
    else:
        assert not status["einrichtungNoetig"]
        request("konto/anmelden", account)
    assert request("konto/status")["benutzer"]["email"] == account["email"]
    request("konto/verwaltung", {})
    folder = request(inbox)
    if phase == "setup":
        assert not folder["vorhanden"]
        print("Verified HTTPS, Umbrel login, code protection and first administrator")
    else:
        assert folder["vorhanden"] and folder["einstellung"]["nachher"] == "erledigt"
        # Ablago waits until a file has stayed unchanged across two directory scans.
        for _ in range(45):
            folder = request(inbox + "/pruefen", {})["stand"]
            if folder["uebernommen"]:
                break
            time.sleep(2)
        assert not folder["fehler"]
        assert len(folder["uebernommen"]) == 1
        entry = folder["uebernommen"][0]
        assert entry["datei"].endswith("scan.pdf")
        ident = entry["mappeId"]
        if phase == "import":
            record.write_text(ident)
        assert record.read_text() == ident
        assert "scan.pdf" in json.dumps(request("mappen/" + ident))
        print("Verified one imported PDF and the saved record after", phase)
    browser.close()
