import os
import secrets
from browser import launch, sync_playwright


def seed(request, site):
    def post(path, payload):
        res = request.post(site+'/api/v1/'+path, data=payload, headers={'Origin': site}, max_redirects=0)
        print(path, res.status, flush=True)
        assert res.ok
    credentials = dict(email='reader@example.com', password='W8!t'+secrets.token_hex(18))
    post('auth/sign-up/email', dict(name='River', **credentials))
    post('auth/sign-in/email', credentials)
    post('user/settings/onboarding/setup', dict(answers=dict(goals=[], holdings=[], tagSets=[])))
    post('user/currencies/base', dict(currencyCode='USD'))
    for name, kind, value in [('Trail fund','saving',1450),('Everyday','current-account',2350),('Pocket money','cash',75),('Rainy days','saving',3800)]:
        post('accounts', dict(name=name, accountCategory=kind, initialBalance=value, currencyCode='USD', type='system'))


if __name__ == '__main__':
    site = os.environ['SITE']
    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(locale='en-GB', viewport={'width':1440,'height':692}, device_scale_factor=2, reduced_motion='reduce', service_workers='block')
        page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(site+'/') else route.abort())
        seed(page.request, site)
        for path, label in [('accounts','Trail fund'), ('settings/categories','Categories')]:
            page.goto(site+'/'+path, wait_until='domcontentloaded')
            try:
                if path == 'accounts':
                    tour = page.get_by_text('Build a dashboard that fits you', exact=True)
                    tour.wait_for(timeout=25000)
                    page.keyboard.press('Escape')
                    tour.wait_for(state='hidden')
                    page.get_by_role('button', name='Collapse sidebar').click()
                    page.mouse.move(640, 5)
                    toast = page.locator('li[data-sonner-toast]').filter(has_text='Timezone set to UTC')
                    toast.locator('[data-close-button]').click()
                    toast.wait_for(state='hidden')
                page.get_by_text('reader@example.com').first.wait_for(state='hidden')
                page.get_by_text(label, exact=False).filter(visible=True).first.wait_for(timeout=25000)
                page.wait_for_function("document.fonts.status==='loaded' && !document.querySelector('[aria-busy=true],.animate-spin,.animate-pulse')", timeout=15000)
                assert page.url.startswith(site+'/'+path)
                assert not page.get_by_text('reader@example.com').first.is_visible()
                page.screenshot(path='screens/'+path.split('/')[-1]+'.png', animations='disabled')
                if path == 'accounts':
                    page.get_by_text('Add transaction', exact=True).filter(visible=True).first.click()
                    page.get_by_text('Expense', exact=True).filter(visible=True).first.wait_for()
                    page.get_by_text('Transfer', exact=True).filter(visible=True).first.wait_for()
                    page.wait_for_function("document.fonts.status==='loaded' && !document.querySelector('[aria-busy=true],.animate-spin')")
                    page.mouse.move(22, 400)
                    page.screenshot(path='screens/entry.png', animations='disabled')
            except Exception:
                page.screenshot(path='screens/diagnosis.png', mask=[page.locator('input,textarea'),page.get_by_text('reader@example.com')])
                raise RuntimeError('View unavailable: '+path) from None
        browser.close()
