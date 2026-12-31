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
    origin=base+":6861"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        ctx=browser.new_context(base_url=origin,locale="en-US",service_workers="block")
        saved=Path(tmp)/'demo-visit.json'
        if phase=='restart':
            import json
            data=json.loads(saved.read_text())
            assert data['cookies']==[] and data['origins'][0]['origin']==origin
            ctx.close()
            ctx=browser.new_context(base_url=origin,locale="en-US",storage_state=data,service_workers="block")
            assert ctx.storage_state()['origins']==data['origins']
        api=ctx.request
        r=api.get("/",max_redirects=0)
        assert r.status in (301,302,303,307,308) and "/app-auth" in r.headers["location"]
        assert api.post(base+"/trpc/user.login", data={"password":owner}, headers={"Origin":base}).ok
        page=ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/",wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button",name=re.compile("^Open ")).click()
        page.wait_for_url(origin+"/**")
        assert page.evaluate("window.isSecureContext && location.origin")==origin
        verify(page,phase,Path(tmp),version)
        if phase=='install':
            import json
            state=ctx.storage_state()
            visits=[entry for o in state['origins'] if o['origin']==origin for entry in o['localStorage'] if entry['name']=='halcyon_first_visit']
            assert len(visits)==1 and visits[0]['value']=='1'
            saved.write_text(json.dumps({'cookies':[],'origins':[{'origin':origin,'localStorage':visits}]}))
        browser.close()


if __name__=="__main__":
    main()
