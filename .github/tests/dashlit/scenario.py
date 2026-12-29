import os
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/login', wait_until='domcontentloaded')
    key = fixture / '.local-test'
    if phase == 'install':
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            stream.write(secrets.token_urlsafe(27))
        page.get_by_text('Need an account? Register').click()
    page.locator('input[autocomplete=username]').fill('Marina')
    page.locator('input[type=password]').fill(key.read_text())
    page.locator('button[type=submit]').click()
    page.wait_for_function("!!localStorage.getItem('bd_token')")
    if phase == 'install':
        def create(route, **data):
            response = page.context.request.post('/api/' + route, data=data, headers={
                'Authorization': 'Bearer ' + page.evaluate("localStorage.getItem('bd_token')")})
            assert response.ok, (route.split('/')[-1], response.status)
            return response.json()

        board = create('dashboards', name='Harbor lights', slug='harbor-lights',
                       description='A coastal field guide', layout='columns', privacy='private')
        for position, (title, items) in enumerate([
                ('Navigation', [('OpenStreetMap', 'openstreetmap.org', 'Coastal paths'),
                                ('OpenSeaMap', 'openseamap.org', 'Harbors and beacons'),
                                ('Wikivoyage', 'wikivoyage.org', 'Travel guides')]),
                ('Weather', [('NOAA', 'noaa.gov', 'Ocean forecasts'),
                             ('Windy', 'windy.com', 'Local wind maps'),
                             ('Met Office', 'metoffice.gov.uk', 'Shipping forecast')]),
                ('Field notes', [('iNaturalist', 'inaturalist.org', 'Wildlife sightings'),
                                 ('eBird', 'ebird.org', 'Seabird records'),
                                 ('Wikimedia', 'commons.wikimedia.org', 'Lighthouse photographs')])]):
            group = create('dashboards/' + board['id'] + '/groups', title=title,
                           itemSize='1x2', position=position)
            for i, (name, host, text) in enumerate(items):
                icon = page.evaluate("""async ([label, color]) => {
                    const c=document.createElement('canvas'); c.width=c.height=96;
                    const ctx=c.getContext('2d');ctx.fillStyle=color;
                    ctx.roundRect(0,0,96,96,25);ctx.fill();ctx.fillStyle='white';
                    ctx.font='bold 54px sans-serif';ctx.textAlign='center';ctx.fillText(label,48,68);
                    const fd=new FormData();fd.append('icon',await new Promise(r=>c.toBlob(r)),'tile.png');
                    const result=await fetch('/api/icons/upload',{method:'POST',body:fd,
                        headers:{Authorization:'Bearer '+localStorage.getItem('bd_token')}});
                    if (!result.ok) throw Error('icon '+result.status);
                    return (await result.json()).icon;
                }""", [name[0], ['#188970', '#2271b6', '#933598', '#346ada', '#df5345',
                                  '#537c30', '#197e65', '#8549ba', '#256785'][position*3+i]])
                create('groups/' + group['id'] + '/items', title=name, description=text,
                       url='https://' + host + '/', position=i, icon=icon)
    else:
        key.unlink()
    page.goto('/harbor-lights')
    expect(page.get_by_text('OpenSeaMap', exact=True).first).to_be_visible(timeout=20000)
    expect(page.get_by_text('Wikimedia', exact=True).first).to_be_visible()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shoot(1)
        page.locator('[title="Edit dashboard"]').click()
        page.locator('[title="Dashboard settings"]').click()
        shoot(2)
        page.get_by_role('button', name='Cancel', exact=True).click()
        page.locator('[title="Add group"]').click()
        page.get_by_label('Title', exact=True).fill('Lighthouses')
        page.get_by_label('Description', exact=True).fill('Beacons along the coast')
        shoot(3)
