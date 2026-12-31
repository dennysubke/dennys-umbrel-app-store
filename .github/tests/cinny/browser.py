"""Run against the authenticated, isolated umbrelOS test VM in CI."""
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from scenario import verify


def main():
    domain, phase, tmp, version = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS")!="true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local",domain):
        raise SystemExit(2)
    owner=sys.stdin.readline().strip()
    base="https://"+domain
    origin=base+":6921"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=["--no-proxy-server"])
        ctx=browser.new_context(base_url=origin,locale="en-US",service_workers="block")
        api=ctx.request
        r=api.get("/",max_redirects=0)
        assert r.status in (301,302,303,307,308) and "/app-auth" in r.headers["location"]
        assert api.post(base+"/trpc/user.login", data={"password":owner}, headers={"Origin":base}).ok
        def local_only(route):
            target=route.request.url
            if target.startswith((base+'/',origin+'/')):
                route.continue_()
            elif target.startswith('https://localhost:18449/_matrix/'):
                try:
                    route.fulfill(response=route.fetch(max_redirects=0))
                except Exception:
                    route.abort()
            else:
                route.abort()
        ctx.route('**/*',local_only)
        page=ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/",wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button",name=re.compile("^Open ")).click()
        page.wait_for_url(origin+"/**")
        assert page.evaluate("window.isSecureContext && location.origin")==origin
        verify(page,phase,Path(tmp),version)
        browser.close()


if __name__=="__main__":
    main()
