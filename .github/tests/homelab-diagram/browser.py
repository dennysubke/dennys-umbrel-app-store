"""Run against the authenticated, isolated umbrelOS test VM in CI."""
import json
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
    origin=base+":6952"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=["--no-proxy-server"])
        saved=Path(tmp)/'diagram-db.json'
        state=None
        if phase=='restart':
            state={'cookies':[], 'origins':[{'origin':origin,'localStorage':[], 'indexedDB':[json.loads(saved.read_text())]}]}
        ctx=browser.new_context(base_url=origin,locale="en-US",storage_state=state,viewport={'width':1500,'height':720})
        ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith((origin+'/',base+'/')) else r.abort())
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
            # Keep only the example autosave, never the Umbrel login or browser profile.
            db=next(db for site in ctx.storage_state(indexed_db=True)['origins'] if site['origin']==origin
                    for db in site['indexedDB'] if db['name']=='homelab-diagram')
            db['stores']=[s for s in db['stores'] if s['name']=='kv']
            kv=db['stores'][0]
            kv['records']=[r for r in kv['records'] if r['key']=='autosave']
            assert len(kv['records'])==1 and 'pfSense' in kv['records'][0]['value']
            saved.write_text(json.dumps(db))
        browser.close()


if __name__=="__main__":
    main()
