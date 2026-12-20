"""Check the real app proxy, translation engine and browser UI on a disposable Umbrel."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18523"
owner = sys.stdin.readline().strip()
sentence = "The train to Hamburg leaves at ten tomorrow morning."

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    guest = pw.request.new_context(
        base_url=origin,
        user_agent="Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
    )
    for route in ["/", "/setup.json", "/languages", "/translate", "/translate_file", "/download_file/test"]:
        assert guest.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(90000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#ready").wait_for()
    expected = {"de", "en", "es", "fr", "it", "nl", "pl", "pt"}
    assert {entry["code"] for entry in context.request.get("/languages").json()} == expected
    page.select_option("#target", "de")
    page.fill("#input", sentence)
    page.click("#translate")
    page.locator("#copy:enabled").wait_for()
    assert "Zug" in page.input_value("#result") and "English" in page.inner_text("#detected")
    page.click("#glossary")
    page.locator(".entry input").first.fill("station")
    page.locator(".entry input").last.fill("Haltestelle")
    page.click("#apply")
    page.select_option("#source", "en")
    page.fill("#input", "station")
    page.locator("#copy:enabled").wait_for()
    expect(page.locator("#result")).to_have_value("Haltestelle")
    page.click("#files")
    page.set_input_files("#upload", {"name": "train.txt", "mimeType": "text/plain", "buffer": sentence.encode()})
    page.click("#send")
    page.locator("#download").wait_for()
    url = page.locator("#download").get_attribute("href")
    assert url.startswith("/download_file/") and guest.get(url, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    with page.expect_download() as downloading:
        page.click("#download")
    assert "Zug" in Path(downloading.value.path()).read_text()
    page.click("#api")
    page.click("#try")
    expect(page.locator("#response")).to_contain_text("translatedText", timeout=60000)
    page.click("#close")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Verified HTTPS login, eight languages, auto detection, glossary, file download and API after", phase)
    guest.dispose()
    browser.close()
