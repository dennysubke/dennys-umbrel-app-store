import os, sys
from browser import launch, sync_playwright


def access(page, key):
    page.locator('#serverUrl').fill('https://umbrel.local')
    page.locator('#apiKey').fill(key)
    page.locator('form button[type=submit]').click()
    page.get_by_role('button', name='Start swiping').click()
    page.wait_for_function("getComputedStyle(document.querySelector('[role=status][aria-live=polite]')).opacity === '0'")
    page.wait_for_function("Array.from(document.images).some(im => im.alt.startsWith('Lake-') && im.complete && im.naturalWidth > 0)")


def views(page):
    for name, button, label in [('deck',None,None), ('albums','Add to album','Lake postcards'), ('settings','Settings','Skip videos')]:
        print(name, flush=True)
        if button:
            page.get_by_role('button',name=button,exact=True).click()
            page.get_by_text(label,exact=True).first.wait_for()
        page.mouse.move(7, 8)
        page.evaluate('async () => {await document.fonts.ready; await Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))}')
        page.screenshot(path='screens/'+name+'.png', animations='disabled')
        if button:
            page.get_by_role('button',name='Close',exact=True).first.click()
            page.get_by_text(label,exact=True).first.wait_for(state='hidden')


if __name__ == '__main__':
    key=sys.stdin.read().strip()
    assert len(key)>18
    site=os.environ['SITE']
    with sync_playwright() as pw:
        browser=launch(pw)
        page=browser.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(site+'/') else r.abort())
        page.on('response', lambda r: print('HTTP',r.status) if r.status>=400 else None)
        page.goto(site)
        try:
            access(page,key)
            views(page)
        except Exception as exc:
            page.screenshot(path='screens/diagnosis.png',mask=[page.locator('input,textarea')])
            import traceback
            print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
            raise RuntimeError('View unavailable') from None
        browser.close()
