"""Exercise the production build behind the Umbrel login and local CA."""
import re
import sys

from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
dashboard = "https://" + domain
origin = dashboard + ":6006"
published = stage in {"published", "restart"}
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    client = context.request
    for route in ["/", "/index.json", "/iframe.html", "/owner-check.txt"]:
        assert client.get(route, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403), route
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": dashboard}).ok
    index = client.get("/index.json").json()["entries"]
    assert sum(entry["type"] == "story" for entry in index.values()) == 11
    assert client.get("/project.json").json()["storybookVersion"] == "11.0.7"
    marker = client.get("/owner-check.txt")
    if published:
        assert marker.ok and marker.text().strip() == "from Files"
        assert client.get("/.hidden").status in (403, 404)
        assert client.get("/linked.txt").status in (403, 404)
    else:
        assert marker.status == 404

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    preview = page.frame_locator("#storybook-preview-iframe")
    title = "My own trails" if published else "Weekend trails"
    expect(preview.get_by_role("heading", name=title)).to_be_visible()
    expect(preview.locator("article")).to_have_count(3)
    print("Verified HTTPS login, active library and folder boundaries", stage)
    if stage == "examples":
        page.get_by_role("tab", name=re.compile("Controls")).click()
        page.get_by_placeholder("Edit string...").fill("Weekend walks")
        expect(preview.get_by_role("heading", name="Weekend walks")).to_be_visible()
        preview.get_by_role("button", name="Easy", exact=True).click()
        expect(preview.locator("article")).to_have_count(1)
        heart = preview.get_by_role("button", name="Save Glacier Lake")
        heart.click()
        expect(heart).to_have_attribute("aria-pressed", "false")
        page.goto("/?path=/docs/components-trail-card--docs")
        expect(preview.get_by_text("Sunrise Ridge", exact=True).first).to_be_visible()
        page.goto("/?path=/docs/guides-publish-on-umbrel--docs")
        expect(preview.get_by_role("heading", name="Publish your own Storybook")).to_be_visible()
        page.goto("/?path=/story/components-packing-list--pack-last-item")
        expect(preview.get_by_text("4 of 4 packed")).to_be_visible()
        page.get_by_role("tab", name=re.compile("Interactions")).click()
        expect(page.get_by_role("button", name=re.compile("Status: passed"))).to_have_count(4)
        page.get_by_role("tab", name=re.compile("Accessibility")).click()
        expect(page.get_by_role("button", name="Rerun accessibility scan")).to_be_visible()
        print("Verified Controls, components, Docs, the publishing guide, Interactions and Accessibility")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto("/?path=/story/explore-trail-collection--short-labels")
        expect(preview.get_by_role("heading", name="Day hikes")).to_be_visible()
        assert preview.locator("body").evaluate("() => document.documentElement.scrollWidth <= innerWidth")
        preview.get_by_role("button", name="Hard", exact=True).click()
        expect(preview.locator("article")).to_have_count(1)
        expect(preview.get_by_text("Violet Summit", exact=True)).to_be_visible()
        print("Verified narrow-screen layout and filter")
    browser.close()
