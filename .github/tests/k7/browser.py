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
    origin=base+":6957"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        import shutil
        import tempfile
        profile=Path(tempfile.mkdtemp(prefix='k7-'+phase,dir='/dev/shm'))
        shutil.copyfile(Path.home()/'.pki/nssdb/cert9.db',profile/'cert9.db')
        ctx=pw.firefox.launch_persistent_context(str(profile),base_url=origin,locale="en-US",firefox_user_prefs={"network.proxy.type":0,"network.trr.mode":5})
        api=ctx.request
        r=api.get("/",max_redirects=0)
        assert r.status in (301,302,303,307,308) and "/app-auth" in r.headers["location"]
        assert api.post(base+"/trpc/user.login", data={"password":owner}, headers={"Origin":base}).ok
        page=ctx.new_page()
        page.set_default_timeout(45000)
        from urllib.parse import urlsplit
        def report(r):
            if r.request.is_navigation_request():
                url=urlsplit(r.url)
                print('Document',r.status,url.scheme,url.path if url.path in ('/','/setup','/sign-in','/app-auth') else 'other')
        page.on('response', report)
        page.goto("/",wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button",name=re.compile("^Open ")).click()
        page.wait_for_url(origin+"/**")
        assert page.evaluate("window.isSecureContext && location.origin")==origin
        verify(page,phase,Path(tmp),version)
        ctx.close()
        shutil.rmtree(profile)


if __name__=="__main__":
    main()