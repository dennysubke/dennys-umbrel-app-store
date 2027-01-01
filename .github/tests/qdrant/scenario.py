from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import random
    rng=random.Random(44)
    for name,n in [('botanical_atlas',240),('field_recordings',72),('garden_guides',46)]:
        path=origin+'/collections/'+name
        assert page.request.put(path,data={'vectors':{'size':8,'distance':'Cosine'}}).ok
        points=[]
        for i in range(n):
            v=[rng.random()/4 for _ in range(8)]
            v[i%4]+=1
            points.append(dict(id=i+1,vector=v,payload=dict(species=['Silver birch','White willow','Scots pine','European beech'][i%4],habitat=['Riverbank','Woodland','Highlands'][i%3],plot=i+1)))
        assert page.request.put(path+'/points?wait=true',data={'points':points}).ok
    def shot(path,name,selector):
        page.goto('/dashboard#/'+path)
        page.locator(selector).first.wait_for()
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(1200)
        page.screenshot(path='screens/'+name+'.png')
    shot('collections','collections','text=botanical_atlas')
    shot('collections/botanical_atlas','points','text=species')
    page.goto('/dashboard#/collection/create')
    page.get_by_placeholder('Example: my-collection').fill('wildflower_index')
    page.get_by_role('button',name='Continue').click()
    shot('collection/create','wizard','[role=dialog]')
    page.goto('/dashboard#/collections/botanical_atlas/visualize')
    page.locator('.view-line').filter(has_text='2000').first.click()
    page.keyboard.press('Control+Enter')
    page.wait_for_timeout(4200)
    page.screenshot(path='screens/map.png')
