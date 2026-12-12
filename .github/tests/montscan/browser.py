"""Install smoke test on a disposable Umbrel. Only synthetic PDFs are used."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["MONTSCAN_ORIGIN"]
dashboard = os.getenv("MONTSCAN_DASHBOARD")
folder = Path(os.environ["MONTSCAN_PASSWORD_FILE"]).parent
port = os.getenv("SFTP_TEST_PORT", "22240")
install = sys.argv[1] == "install"
sample = folder / "sample.pdf"
known = folder / "known_hosts"


def sftp():
    ask = folder / "ask.sh"
    ask.write_text('#!/bin/sh\ncat "$MONTSCAN_PASSWORD_FILE"\n')
    ask.chmod(0o700)
    env = dict(os.environ, SSH_ASKPASS_REQUIRE="force", SSH_ASKPASS=str(ask), DISPLAY=":0")
    # OpenSSH remembers the host key on first connect and requires it after restart.
    args = ["sftp", "-F", "/dev/null", "-P", port, "-oUserKnownHostsFile=" + str(known),
            "-oStrictHostKeyChecking=" + ("accept-new" if install else "yes"),
            "-oPreferredAuthentications=password", "-oNumberOfPasswordPrompts=1",
            "scanner@127.0.0.1"]
    cmd = "put sample.pdf test.pdf" if install else "ls"
    subprocess.run(args, cwd=folder, input=cmd + "\nbye\n", text=True, env=env,
                   check=True, timeout=30)
    assert known.stat().st_size


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    context = browser.new_context(locale="en-US")
    client = context.request
    if dashboard:
        for path in ("/", "/api/status", "/download/test"):
            assert client.get(origin + path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-montscan-host"},
                           headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.goto(origin)
    expect(page.locator("h1:visible")).to_have_text("Scan inbox")

    def wait_for(check, seconds=630):
        last = ""
        for _ in range(seconds // 3):
            data = client.get(origin + "/api/status").json()
            state = (data["model"], data["scanner"], len(data["files"]))
            if last != state:
                print("Model, scanner, PDF count", state, flush=True)
                last = state
            if check(data):
                return data
            time.sleep(3)
        raise AssertionError("Montscan did not reach expected state")

    def named(count):
        result = wait_for(lambda data: len([row for row in data["files"]
                          if row["folder"] == "documents"]) == count)
        files = result["files"]
        for file in files:
            assert not re.fullmatch(r"scan_\d{8}_\d{6}(_\d+)?\.pdf", file["name"]), file["name"]
            assert client.get(origin + "/download/" + file["id"]).body() == sample.read_bytes()
        return files

    wait_for(lambda s: s["model"] == "ready" and s["scanner"])
    page.get_by_role("link", name="Scanner").click()
    expect(page.locator("#receiver")).to_have_text("Listening", timeout=15000)
    expect(page.locator("dl")).to_contain_text("22240")
    if install:
        pdf = context.new_page()
        pdf.set_content("<main style='font:32px Arial;padding:60px'><h1>INVOICE</h1>"
                        "North Sea Printing<br>10 December 2026<br>Paper supplies<br>Total EUR 250</main>")
        pdf.pdf(path=sample)
        pdf.close()
        assert client.post(origin + "/api/upload", data=sample.read_bytes()).status == 403
        assert client.post(origin + "/api/upload", data=b"not a PDF", headers={"X-Montscan": "1"}).status == 400
        page.get_by_role("link", name="Inbox", exact=True).click()
        page.locator("#picker").set_input_files(sample)
        first = named(1)[0]
        print("Browser PDF was named", first["name"], flush=True)
        page.get_by_role("link", name="Documents", exact=True).first.click()
        page.locator("#all .edit").first.click(timeout=20000)
        page.locator("#newName").fill("../invalid")
        page.locator("#confirm").click()
        expect(page.locator("#warning")).to_contain_text("filename")
        page.locator("#newName").fill("Reviewed.pdf")
        page.locator("#confirm").click()
        expect(page.locator("#all")).to_contain_text("Reviewed.pdf")
        with page.expect_download() as downloaded:
            page.locator("#all .save").click()
        assert downloaded.value.path().read_bytes() == sample.read_bytes()
    sftp()
    docs = named(2)
    assert "Reviewed.pdf" in [f["name"] for f in docs]
    if install:
        print("Scanner PDF was named", next(f["name"] for f in docs if f["name"] != "Reviewed.pdf"))
    print("Verified two intact PDFs and SFTP on", sys.argv[1])
    page.set_viewport_size({"width": 375, "height": 760})
    page.get_by_role("link", name="Documents", exact=True).first.click()
    page.locator("#query").fill("reviewed")
    expect(page.locator("#all .row")).to_have_count(1, timeout=15000)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if not install:
        page.locator("#all .trash").click()
        page.locator("#confirm").click()
        expect(page.locator("#all .row")).to_have_count(0)
        named(1)
    browser.close()
