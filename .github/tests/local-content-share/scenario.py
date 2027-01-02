"""Exercise the shared clipboard through the authenticated Umbrel proxy."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    name = "Ferry.txt"
    text = "Meet at pier 12 at noon."
    page.goto("/")
    expect(page.locator("#new-button")).to_be_visible()
    entry = page.get_by_text(name, exact=True)
    if phase == "install":
        expect(entry).to_have_count(0)
        page.locator("#new-button").click()
        form = page.locator("#new-item-form")
        form.locator('input[name="name"]').fill(name)
        form.locator('textarea[name="content"]').fill(text)
        expect(form.locator('input[name="expiry"]')).to_have_value("Never")
        with page.expect_response(lambda r: r.url.endswith("/submit") and r.request.method == "POST") as saved:
            form.locator('button[type="submit"]').click()
        assert saved.value.status == 303
    expect(entry).to_be_visible()
    result = page.request.get("/raw/text/" + name)
    assert result.status == 200 and result.text() == text
    print(f"{phase}: exact clipboard text and name verified")
