import os,uuid
from playwright.sync_api import expect

def seed():
    ops=[]
    def add(entity,name,**kwargs):
        key=-len(ops)-1
        ops.append(dict(id=str(uuid.uuid4()),entity=entity,action='create',entity_id=key,values=dict(name=name,**kwargs)))
        return key
    for title,icon,section,products in [('Sunday brunch','🥐','Fruit stand',['Blood oranges','Raspberries','Pears']),('Pizza night','🍕','Deli',['Mozzarella','Olives']),('Farmers market','🥕','Greens',['Kale','Mint']),('Picnic by the lake','🧺','Bakery',['Baguette','Cookies']),('Coffee corner','☕','Roaster',['Brazil blend'])]:
        lid=add('list',title,icon=icon)
        for name,foods in ([(section,products),('Bakery',['Sourdough','Croissants']),('Dairy',['Greek yogurt','Salted butter']),('Pantry',['Maple syrup']),('Flowers',['Tulips'])] if title=='Sunday brunch' else [(section,products)]):
            sid=add('section',name,list_id=lid)
            for i,food in enumerate(foods):add('item',food,section_id=sid,quantity=i+1)
    return dict(client_id=str(uuid.uuid4()),operations=ops)

def capture(p,mode,shot):
    p.locator('input[name=username]').wait_for()
    shot('login')
    req=p.request
    assert req.post('/login',form=dict(username='admin',password=os.environ['APP_PASSWORD'])).ok
    res=req.post('/api/offline/sync',data=seed())
    assert res.ok,res.status
    p.goto('/')
    link=p.locator('a[href^="/lists/"]:visible').filter(has_text='Sunday brunch').first
    link.wait_for()
    shot('home')
    link.click()
    p.locator('#sections-list').get_by_text('Raspberries',exact=True).first.wait_for()
    shot('list')
    p.locator('button:visible').evaluate_all('els=>els.filter(e=>e.getAttribute("@click")==="showManageSections = true")[0].click()')
    modal=p.locator('[x-show="showManageSections"]:visible')
    modal.get_by_text('Bakery',exact=True).first.wait_for()
    p.evaluate('Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations===1).map(a=>a.finished.catch(()=>{})))')
    shot('sections')
