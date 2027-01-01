from browser import launch, sync_playwright
import sys, re, subprocess, time
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    def snap(label):
        page.evaluate('document.fonts.ready')
        page.wait_for_function("() => !document.querySelector('[data-stale=true]') && ![...document.querySelectorAll('input,summary')].some(e=>Number(getComputedStyle(e).opacity)<0.5)")
        page.screenshot(path='screens/'+label+'.png',animations='disabled')
    try:
        page.goto('/')
        url=page.get_by_placeholder('https://www.youtube.com/watch?v=...')
        url.fill('http://footage:8000/AlpineTrail.mp4')
        url.press('Enter')
        name=page.get_by_role('textbox',name=re.compile('Video name')).first
        page.get_by_text('AlpineTrail',exact=True).first.wait_for(timeout=65000)
        name.fill('Mountain Workshop')
        name.press('Enter')
        page.get_by_text('Video Quality',exact=False).first.wait_for()
        page.locator('[data-stale="true"]').first.wait_for(state='hidden')
        page.get_by_text('AlpineTrail',exact=True).first.evaluate("e=>e.scrollIntoView({block:'start'})")
        snap('source')
        for label,title in [('extras','Video Embedding'),('advanced','Advanced Options'),('quality','Video Quality')]:
            target=page.locator('summary').filter(has_text=title).first
            target.click()
            target.evaluate("e=>e.scrollIntoView({block:'start'})")
            text={'extras':'Embed subtitles into the video','advanced':'Remove temporary files after successful download','quality':'Select a download quality profile mode:'}[label]
            page.get_by_text(text,exact=False).first.wait_for()
            page.locator('[data-stale="true"]').first.wait_for(state='hidden')
            page.evaluate('Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))')
            snap(label)
            target.click()
            page.get_by_text(text,exact=False).first.wait_for(state='hidden')
        page.get_by_role('button',name=re.compile(r'Download$')).first.click()
        for _ in range(60):
            if subprocess.check_output(['docker','exec','cinema-app','find','/data/videos','-type','f','-size','+102400c']).strip():
                break
            time.sleep(2)
        else:
            raise AssertionError('No saved media')
        snap('saved')
    except Exception:
        snap('diagnosis')
        raise
    finally:
        browser.close()
