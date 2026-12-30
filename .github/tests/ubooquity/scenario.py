from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect
import os
import time


def verify(page,phase,fixture,version):
    origin=urlsplit(page.url).netloc
    page.route('**/*',lambda r:r.continue_() if urlsplit(r.request.url).netloc==origin else r.abort())
    stage='admin'
    page.set_viewport_size({'width':1440,'height':704})
    def snap(name):
        if phase=='install':
            Path('shots').mkdir(exist_ok=True)
            page.mouse.move(1405,660)
            page.evaluate('document.fonts.ready')
            page.screenshot(path='shots/'+name+'.png',animations='disabled')
    def sign_in():
        page.locator('input[ng-model="password"]').fill(os.environ['LIBRARY_TEST'])
        page.locator('[ng-click="submitForm()"]:visible').first.click()
    try:
        page.goto('/admin')
        if phase=='install':
            page.locator('input[ng-model="repeatedpassword"]').fill(os.environ['LIBRARY_TEST'])
            sign_in()
            page.locator('input[ng-model="repeatedpassword"]').wait_for(state='detached')
            page.goto('/admin')
        page.locator('form input[ng-model="password"], [ng-click="saveConfig()"]').first.wait_for(state='attached')
        if page.locator('input[ng-model="password"]').count():sign_in()
        elif phase=='restart':raise AssertionError('Admin login not enforced')
        page.locator('[ng-click="saveConfig()"]').first.wait_for(state='attached')
        stage='version'
        res=page.request.get('/admin-api/version')
        assert res.ok and version in res.text()
        stage='library'
        page.goto('/')
        page.locator('#comics').click()
        stage='shelf'
        deadline=time.monotonic()+70
        while time.monotonic()<deadline:
            items=page.locator('.thumb a[onclick*="loadBookDetails"]')
            if items.count()>=12:break
            links=page.locator('a.rootlink, .thumb a:not([onclick])')
            if links.count():links.first.click()
            else:
                page.wait_for_timeout(1200)
                page.reload()
        expect(items).to_have_count(12)
        page.wait_for_function('()=>Array.from(document.querySelectorAll(".thumb img")).every(i=>i.complete && i.naturalWidth>60)')
        snap('shelf')
        stage='details'
        items.first.click()
        page.locator('#details_read').wait_for()
        page.wait_for_function('()=>document.querySelector("#details_cover img")?.naturalWidth>60')
        snap('details')
        stage='download'
        response=page.request.get(page.locator('#details_download').evaluate('e=>e.href'))
        assert response.ok and response.body()[:2]==b'PK'
        stage='reader'
        page.locator('#details_read').click()
        page.wait_for_function("""()=>{const c=document.querySelector('#contentCanvas');if(!c||c.width<400)return false;
          const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
          for(let j=0;j<a.length;j+=1600)if(a[j+3]&&Math.abs(a[j]-a[j+2])>30)return true;
          return false}""")
        snap('reader')
    except Exception:
        print('controls', [page.locator(q).count() for q in ['#loginform','#passwordform','#bannerlogo','a.rootlink','#details_read','#contentCanvas']])
        print(phase,stage,len(page.frames),page.locator('.thumb').count(),page.locator('input[type=password]').count())
        if urlsplit(page.url).netloc==origin and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,#admin,md-content')])
        raise AssertionError('Library check failed: '+stage) from None
