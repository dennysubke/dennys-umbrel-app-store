import sys,uuid,time
from pathlib import Path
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

def verify(page,phase,fixture,version):
    api=page.request
    secret=sys.stdin.readline().strip()
    assert len(secret)>=8
    try:
        page.locator('input[name=username]').wait_for()
        assert api.get('/api/offline/snapshot',max_redirects=0).status in (302,303,401,403,307)
        assert api.post('/login',form=dict(username='admin',password=secret)).ok
        assert api.get('/api/version').json()['current'].lstrip('v')==version
        if phase=='install':
            batch=seed()
            for _ in range(2):
                assert api.post('/api/offline/sync',data=batch).ok
        page.goto('/')
        link=page.locator('a[href^="/lists/"]:visible').filter(has_text='Sunday brunch')
        expect(link).to_have_count(1)
        link.click()
        section=page.locator('#sections-list')
        section.get_by_text('Raspberries',exact=True).first.wait_for()
        if phase=='install':
            form=page.locator('#add-item-form')
            form.locator('#item-name-input').fill('Nectarines')
            form.locator('button[type=submit]').click()
        section.get_by_text('Nectarines',exact=True).first.wait_for()
        for _ in range(60):
            rows=api.get('/api/offline/snapshot').json()['items']
            names=[row['name'] for row in rows]
            if 'Nectarines' in names:break
            time.sleep(0.5)
        assert names.count('Nectarines')==names.count('Raspberries')==1
    except Exception as exc:
        Path('diagnostics').mkdir(exist_ok=True)
        print(phase,type(exc).__name__,page.locator('form:visible').count(),page.locator('#sections-list:visible').count())
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea')])
        raise AssertionError('Koffan shopping flow failed at line '+str(last_line(exc))) from None

def last_line(exc):
    trace=exc.__traceback__
    return trace.tb_lineno
