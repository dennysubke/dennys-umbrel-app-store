from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import re
    def rpc(name,**args):
        res=page.request.post(origin+'/api/v1/invoke/'+name,data=args)
        assert res.ok,(name,res.status)
        return res.json()
    prefs=rpc('get_preferences')
    prefs['language']='en'
    assert rpc('update_preferences',prefs=prefs)['language']=='en'
    for i,title in enumerate(['Sketch the book cover','Choose a typeface','Proofread chapter four','Send illustrations to the printer']):
        rpc('save_task',cmd=dict(title=title,estimated_mins=15*(i+1)))
    page.goto('/')
    def shot(name):
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(800)
        page.screenshot(path='screens/'+name+'.png')
    page.get_by_role('slider').first.wait_for()
    print('runtime',page.locator('meta[name=pomodorum-runtime]').count(),'labels',page.locator('aside button,main input').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label')||e.title)"),flush=True)
    shot('initial')
    page.get_by_placeholder('Intention',exact=True).fill('Review the final page proofs')
    page.keyboard.press('Tab')
    shot('dial')
    for label in ('Tasks','Agenda','Settings','Focus'):
        page.locator('aside').get_by_role('button',name=re.compile('^'+label+'$',re.I)).click()
        shot(label.lower())
    rpc('start_focus',cmd=dict(intention='Sketch the book cover',notes='',duration_mins_override=25,skip_breathing=True))
    page.reload()
    page.get_by_role('button',name=re.compile('^Pause$',re.I)).wait_for()
    shot('session')
