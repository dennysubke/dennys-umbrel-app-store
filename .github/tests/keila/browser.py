"""Use only synthetic data. No provider, external recipients or real mail."""
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:5102"
password = sys.stdin.read().strip()
project = "Field Notes"
subject = "A guide to the night sky"
views = Path(os.environ["RUNNER_TEMP"]) / "keila" / "views"
views.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(viewport={"width": 1440, "height": 976}, device_scale_factor=1.5, locale="en-US")
    page.set_default_timeout(15000)

    def visit(path):
        response = page.goto(origin + path)
        assert response.ok, f"{response.status} for {path}"

    def capture(name):
        page.evaluate("document.fonts.ready")
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        page.screenshot(path=views / (name + ".png"), animations="disabled")

    visit("/auth/register")
    assert "Registration disabled" in page.locator("body").inner_text()
    visit("/auth/login")
    page.locator('input[type=email]').fill("admin@keila.invalid")
    page.locator('input[type=password]').fill(password)
    page.locator("form[action$='/auth/login'] button").click()
    page.wait_for_url(origin + "/")
    if sys.argv[2] == "create":
        visit("/projects/new")
        page.locator("#project_name").fill(project)
        page.locator('button[form="form"]').click()
        page.wait_for_url(re.compile(r"/projects/(?!new$)[^/]+$"))
        path = page.url.removeprefix(origin)
        capture("project")
        for full_name in ["Samir Khan", "June Brooks", "Leo Martin", "Yara Silva",
                          "Ezra Reed", "Mia Chen", "Noah Wilson", "Ana Rivera"]:
            first, last = full_name.split()
            visit(path + "/contacts/new")
            page.locator("#contact_email").fill(first.lower() + "@example.org")
            page.locator("#contact_first_name").fill(first)
            page.locator("#contact_last_name").fill(last)
            page.locator('button[form="form"]').click()
            page.wait_for_url(origin + path + "/contacts")
        capture("contacts")
        visit(path + "/forms/new")
        page.locator(".phx-connected").first.wait_for(state="attached")
        page.locator("#form_name").fill("Field Notes newsletter")
        page.locator('input[name$="[intro_text]"]').fill("One story from the outdoors, every Sunday.")
        page.locator('input[name$="[submit_label]"]').fill("Subscribe to Field Notes")
        page.locator("h1").first.click()
        page.wait_for_timeout(800)
        capture("form")
        visit(path + "/campaigns/new")
        page.locator("#campaign_subject").fill(subject)
        page.locator('label[for$="_markdown"]').click()
        capture("formats")
        page.locator("#form button.button--cta").click()
        page.locator(".phx-connected").first.wait_for(state="attached")
        page.locator('textarea[id$="-text-body"]:visible').first.fill(
            "# An evening under the stars\n\n"
            "This Sunday, leave the city lights behind. Meet us at the old observatory "
            "for a short walk and a first look at the winter sky.\n\n"
            "## What to bring\n\n"
            "- A warm jacket and a blanket\n- A small red torch\n- A flask of tea\n\n"
            "**Meet at the north gate at 6 pm.**\n\nSee you there,\n\nThe Field Notes team"
        )
        page.locator("h1").first.click()
        page.wait_for_timeout(1200)
        capture("campaign")
        page.locator('button[form="campaign"]').click()
        page.wait_for_timeout(900)
    else:
        page.get_by_text(project, exact=True).first.click()
        page.locator("h1").filter(has_text=project).first.wait_for()
        path = page.url.removeprefix(origin)
        visit(path + "/contacts")
        page.get_by_text("ana@example.org", exact=False).first.wait_for()
        visit(path + "/campaigns")
        page.get_by_text(subject, exact=False).first.wait_for()
    browser.close()
