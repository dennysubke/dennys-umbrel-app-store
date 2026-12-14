"""Test the first owner, a survey respondent and local S3 uploads through LAN HTTPS."""
import base64
import json
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
origin = f"https://{domain}:18275"
dashboard = f"https://{domain}"
saved = Path(folder) / "survey.json"
email = "owner@example.org"
pixel = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
expect.set_options(timeout=35000)


def upload(client, workspace):
    signed = client.post("/api/v1/management/storage", headers={"Origin": origin}, data={
        "workspaceId": workspace, "fileName": "landscape.png", "fileType": "image/png",
    })
    assert signed.ok, signed.status
    form = signed.json()["data"]
    assert form["signedUrl"].rstrip("/") == origin + "/formbricks", urlsplit(form["signedUrl"]).hostname
    fields = dict(form["presignedFields"])
    fields["file"] = {"name": "landscape.png", "mimeType": "image/png", "buffer": pixel}
    result = client.post(form["signedUrl"], multipart=fields)
    assert result.ok, result.status
    assert client.get(form["fileUrl"]).body() == pixel
    print("Signed upload verified")
    return form["fileUrl"]


def setup(page, password):
    page.goto("/")
    page.locator('a[href="/setup/signup"]').click()
    page.get_by_test_id("signup-show-login").click()
    page.get_by_test_id("signup-name").fill("Test Owner")
    page.get_by_test_id("signup-email").fill(email)
    page.get_by_test_id("signup-password").fill(password)
    page.get_by_test_id("signup-submit").click()
    page.wait_for_url(re.compile(r"/auth/signup-without-verification-success"))
    print("Administrator created")


def login(page, password):
    page.goto("/auth/login")
    button = page.get_by_role("button", name=re.compile("Log in with Email", re.I))
    button.click()
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(password)
    button.click()
    page.wait_for_url(re.compile(r"/(setup/organization|organizations/|workspaces/)"))
    print("Logged into Formbricks")


def publish(page):
    if "/setup/organization/create" in page.url:
        page.locator('input[name="name"]').fill("Travel club")
        page.locator('button[type="submit"]').click()
        page.wait_for_url(re.compile(r"(/invite|/workspaces/new/survey)"))
        if "/invite" in page.url:
            page.goto("/")
    page.get_by_text("Start from scratch", exact=True).first.click()
    page.wait_for_url(re.compile(r"/workspaces/[^/]+/surveys/[^/]+/edit"))
    workspace, survey = re.search(r"/workspaces/([^/]+)/surveys/([^/]+)/edit", page.url).groups()
    expect(page.get_by_text("What would you like to know?").first).to_be_visible()
    print("Survey created")
    page.get_by_role("button", name="Save & Close", exact=True).click()
    dialog = page.get_by_role("dialog").filter(has_text="Who can view this survey")
    page.wait_for_function("""() => location.pathname.endsWith('/summary') ||
      [...document.querySelectorAll('[role=dialog]')].some(e => e.textContent.includes('Who can view this survey'))""")
    if dialog.is_visible():
        dialog.get_by_role("radio", name=re.compile("^Visible to ")).click()
        dialog.get_by_role("button", name="Activate", exact=True).click()
    page.wait_for_url(re.compile(r"/surveys/[^/]+/summary"))
    print("Survey published")
    return workspace, survey


def respond(guest, survey):
    guest.goto("/s/" + survey)
    answer = guest.get_by_role("textbox").first
    start = guest.get_by_role("button", name=re.compile(r"start|let.s go", re.I)).first
    expect(answer.or_(start).first).to_be_visible()
    if not answer.is_visible():
        start.click()
    answer.fill("Weekend train")
    guest.get_by_role("button", name=re.compile(r"^(\s*)(finish|submit|next|send|done)", re.I)).first.click()
    expect(answer).to_be_hidden()
    print("Submitted a response without an Umbrel or Formbricks session")


def check(browser, owner, guest):
    admin = owner.context.request
    public = guest.context.request
    for private in ["/", "/setup/signup", "/api/v1/management/storage"]:
        assert public.get(private, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    script = public.get("/js/surveys.umd.cjs?v=test", max_redirects=0)
    assert script.ok and "javascript" in script.headers.get("content-type", ""), script.status
    assert public.get("/formbricks", max_redirects=0).status == 405
    assert admin.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                      headers={"Origin": dashboard}).ok
    assert admin.get("/health/ready").json()["status"] == "ready"
    if phase == "install":
        password = "F9!" + secrets.token_hex(14)
        setup(owner, password)
        login(owner, password)
        workspace, survey = publish(owner)
        image = upload(admin, workspace)
        saved.write_text(json.dumps([password, workspace, survey, image]))
        respond(guest, survey)
    else:
        password, workspace, survey, image = json.loads(saved.read_text())
        login(owner, password)
        guest.goto("/s/" + survey)
        expect(guest.get_by_text("What would you like to know?").first).to_be_visible()
    private_image = image.replace("/public/", "/private/")
    assert private_image != image
    assert public.get(private_image, max_redirects=0).status in (401, 403)
    asset = public.get(image, max_redirects=0)
    assert asset.body() == pixel, asset.status
    owner.goto(f"/workspaces/{workspace}/surveys/{survey}/responses")
    expect(owner.get_by_text("Weekend train", exact=False).first).to_be_visible()
    print("Response and file verified on", phase)


with sync_playwright() as pw:
    chrome = pw.chromium.launch()
    pages = [chrome.new_page(base_url=origin, locale="en-US", timezone_id="UTC") for _ in range(2)]
    for p in pages:
        p.set_default_timeout(40000)
        p.on("response", lambda r: print("HTTP", r.status, urlsplit(r.url).path[:140])
             if r.status >= 400 and r.request.resource_type in ("document", "xhr", "fetch", "script") else None)
    pages[1].on("response", lambda r: print("Respondent", r.status, urlsplit(r.url).path[:140])
                if 300 <= r.status < 400 or "/client/" in r.url else None)
    try:
        check(chrome, *pages)
    except Exception:
        for p in pages:
            print("Page", urlsplit(p.url).path[:120], p.locator("body").inner_text(timeout=3000)[:450])
        raise
    finally:
        chrome.close()
