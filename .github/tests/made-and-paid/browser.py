"""Run only against the ephemeral Umbrel instance created by install.sh."""
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright


def main():
    domain, phase, folder = sys.argv[1:]
    if (os.getenv("GITHUB_ACTIONS") != "true" or phase not in ("install", "restart")
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain)):
        raise SystemExit(2)
    os.umask(0o077)
    owner, password = sys.stdin.readline().strip(), sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":8518"
    state = Path(folder) / "records.json"
    email = "owner@example.com"
    attachment = b"%PDF-1.4\nUmbrel test attachment\n%%EOF"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-GB", timezone_id="Europe/Prague")
        api = ctx.request
        anon = pw.request.new_context(base_url=origin)
        for path in ("/", "/register", "/login", "/dashboard", "/invoices", "/files/1",
                     "/api/health/progress", "/oauth/authorize", "/mcp/approvals/example"):
            response = anon.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        for _ in range(45):
            if api.get("/up").ok:
                break
            time.sleep(2)
        else:
            raise RuntimeError("Made & Paid did not become ready behind the gateway")
        page.goto("/")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        assert anon.get("/api/user", headers={"Accept": "application/json"}, max_redirects=0).status == 401
        meta = anon.get("/.well-known/oauth-authorization-server", max_redirects=0)
        assert meta.ok and meta.json()["issuer"].rstrip("/") == origin, meta.status
        print("Verified HTTPS, protected setup and workspace, API authentication and MCP discovery")
        if phase == "install":
            page.wait_for_url("**/register")
            page.locator("#name").fill("Birch Studio")
            page.locator("#country").select_option("CZ")
        else:
            page.wait_for_url("**/login")
            assert not page.locator('a[href="/register"]').count()
        page.locator("#email").fill(email)
        page.locator("#password").fill(password)
        page.locator('form button[type="submit"]').click()
        page.wait_for_url("**/dashboard")
        page.get_by_role("button", name="Quick create").wait_for()
        print("Owner dashboard ready")
        document = api.get("/dashboard").text()
        match = re.search(r'<script data-page="app" type="application/json">(.*?)</script>', document, re.S)
        assert match, "Missing Inertia metadata"
        version = json.loads(match[1])["version"]

        def post(path, **payload):
            csrf = next(c["value"] for c in ctx.cookies(origin) if c["name"] == "XSRF-TOKEN")
            headers = {"Accept": "application/json", "X-XSRF-TOKEN": unquote(csrf), "Origin": origin,
                       "Referer": origin + ("/invoices/create" if path == "/files" else "/dashboard")}
            res = api.post(path, headers=headers, max_redirects=0, **payload)
            if res.status not in (302, 303):
                fields = list(res.json().get("errors", {})) if res.status == 422 else []
                raise RuntimeError(f"POST {path} returned {res.status}, invalid fields {fields}")
            return urlsplit(res.headers["location"]).path

        def inertia(path):
            res = api.get(path, headers={"X-Inertia": "true", "X-Inertia-Version": version or ""})
            assert res.ok, (path, res.status)
            return res.json()

        if phase == "install":
            contact = post("/contacts", data={
                "name": "Harbor Studio", "type": "customer", "country": "CZ", "street": "Testovaci 1",
                "city": "Praha", "zip": "110 00", "identities": [{"type": "cz-ico", "code": "12345678"}]})
            contact_id = int(contact.rstrip("/").split("/")[-1])
            after = post("/files", multipart={
                "file": {"name": "proof.pdf", "mimeType": "application/pdf", "buffer": attachment}})
            flash = inertia(after)
            uploaded = {**(flash["props"].get("flash") or {}), **(flash.get("flash") or {})}["uploadedFile"]
            file_id = (json.loads(uploaded) if isinstance(uploaded, str) else uploaded)["id"]
            today = datetime.now(ZoneInfo("Europe/Prague")).date().isoformat()
            invoice = post("/invoices", data={
                "contact_id": contact_id, "issued_on": today, "attachment_ids": [file_id],
                "lines": [{"name": "Typesetting", "quantity": "1", "unit_name": "",
                           "unit_price": "1250", "vat_rate": "0"}]})
            assert re.fullmatch(r"/invoices/[0-9]+", invoice)
            state.write_text(json.dumps([invoice, file_id, contact]))
        invoice, file_id, contact = json.loads(state.read_text())
        assert inertia(contact)["props"]["contact"]["name"] == "Harbor Studio"
        details = inertia(invoice)["props"]["invoice"]
        assert details["number"] and details["total"] == "1250.00"
        data = api.get(f"/files/{file_id}")
        assert data.ok and data.body() == attachment
        pdf = api.get(invoice + "/pdf")
        assert pdf.ok and pdf.body().startswith(b"%PDF-") and len(pdf.body()) > 1000, pdf.status
        shared = anon.get("/public/invoices/" + details["token"], max_redirects=0)
        assert shared.ok and "PublicInvoices" in shared.text(), shared.status
        print("Verified contact, invoice, attachment bytes, PDF export and token link after", phase)
        for _ in range(55):
            progress = api.get("/api/health/progress", max_redirects=0)
            if progress.ok and progress.json()["status"] == "ok":
                break
            time.sleep(2)
        else:
            raise RuntimeError("Worker or scheduler did not report progress")
        print("Verified worker and scheduler progress")
        anon.dispose()
        browser.close()


if __name__ == "__main__":
    main()
