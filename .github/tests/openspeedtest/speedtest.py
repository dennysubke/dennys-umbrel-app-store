"""Exercise the local test payloads and the browser UI through the installed app."""
from hashlib import sha256

from playwright.sync_api import sync_playwright

DASHBOARD = "http://localhost"
APP = DASHBOARD + ":3048"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport={"width": 1184, "height": 600})
    api = context.request
    for endpoint in ("/", "/downloading", "/upload"):
        assert api.get(APP + endpoint, max_redirects=0).status in {302, 303, 307, 308, 401, 403}
    login = api.post(DASHBOARD + "/trpc/user.login", data={"password": "disposable-openspeedtest-host"},
                     headers={"Origin": DASHBOARD})
    assert login.ok, login.status

    download = api.get(APP + "/downloading")
    assert download.status == 200 and "no-store" in download.headers["cache-control"]
    assert sha256(download.body()).hexdigest() == "c0b8afe4deee9bf0febf81963f1b7aa0bad65a4064cf043eec94499edbc8da6c"
    download.dispose()
    upload = api.post(APP + "/upload", data=bytes(35 * 1024 * 1024),
                      headers={"Content-Type": "application/octet-stream"})
    assert upload.status == 200 and upload.body() == b"", upload.status

    page = context.new_page()
    page.goto(APP + "/?XHR=2")
    # Bound loopback traffic while leaving the application's XHR requests intact.
    network = context.new_cdp_session(page)
    network.send("Network.enable")
    network.send("Network.emulateNetworkConditions", {
        "offline": False, "latency": 5, "downloadThroughput": 12_000_000, "uploadThroughput": 8_000_000,
    })
    page.locator("#startButtonDesk").click()
    page.wait_for_function("document.querySelector('#resultsData')?.hasAttributeNS('http://www.w3.org/1999/xlink', 'href')",
                           timeout=120_000)
    for element in ("downResult", "upRestxt", "pingResult", "jitterDesk"):
        value = float(page.locator("#" + element).text_content())
        assert value >= 0 if element in {"pingResult", "jitterDesk"} else value > 0, (element, value)
    print("Passed authenticated download, 35 MiB upload, browser download/upload, ping and jitter.")
    browser.close()
