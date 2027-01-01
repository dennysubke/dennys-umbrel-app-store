import math
import struct


def vase():
    # Fluted sample vase, no printer connection or hardware commands.
    rings=[]
    for i in range(25):
        pts=[]
        for k in range(96):
            t=math.pi*k/48
            r=29+9*math.sin(i/4)+3*math.cos(12*t+i*.34)
            pts.append((r*math.cos(t),r*math.sin(t),i*4))
        rings.append(pts)
    faces=[]
    for k in range(96):
        j=(k+1)%96
        faces.extend([((0,0,0),rings[0][j],rings[0][k]),((0,0,96),rings[-1][k],rings[-1][j])])
        for a,b in zip(rings,rings[1:]):
            faces.extend([(a[k],a[j],b[j]),(a[k],b[j],b[k])])
    return bytes(80)+struct.pack('<I',len(faces))+b''.join(struct.pack('<12fH',0,0,0,*a,*b,*c,0) for a,b,c in faces)

import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    assert version=='0.6.7'
    api=page.context.request
    assert api.get('/api/healthz').json()['status']=='ok'
    expect(page.get_by_role('button',name='Prepare',exact=True)).to_be_visible(timeout=90000)
    def click(label):
        page.get_by_role('button',name=label,exact=True).click()
    marker=fixture/'project-id'
    if phase=='install':
        page.locator('.app-menu-button:visible').click()
        page.get_by_text('Setup',exact=True).click()
        page.locator('.setup-model').first.wait_for()
        page.locator('.setup-model').first.click()
        click('Next')
        click('Next')
        click('Skip')
        click('Next')
        click('Start printing')
        with page.expect_file_chooser() as picker:
            page.keyboard.press('Control+i')
        picker.value.set_files({'name':'Fluted vase.stl','mimeType':'model/stl','buffer':vase()})
        action=page.get_by_role('button',name='Slice plate',exact=True)
        expect(action).to_be_enabled()
        with page.expect_response(lambda r:r.url.endswith('/api/jobs') and r.request.method=='POST',timeout=90000) as job:
            action.click()
        assert job.value.ok
        expect(page.get_by_role('button',name=re.compile('^Export (G-code|sliced file)$')).first).to_be_enabled(timeout=180000)
        click('Preview')
        expect(page.get_by_role('button',name='Preview',exact=True)).to_have_attribute('aria-pressed','true')
        jobs=api.get('/api/jobs').json()
        done=next(j for j in jobs if j['state']=='done')
        assert re.fullmatch('[a-zA-Z0-9_-]+',done['id'])
        output=api.get('/api/jobs/'+done['id']+'/download',max_redirects=0)
        assert output.ok and len(output.body())>1000 and (output.body().startswith(b'PK') or b'G1 ' in output.body())
        projects=api.get('/api/projects').json()
        project=next(p for p in projects if 'Fluted vase' in str(p))
        assert re.fullmatch('[a-zA-Z0-9_-]+',project['id'])
        marker.write_text(project['id'])
    response=api.get('/api/projects/'+marker.read_text(),max_redirects=0)
    assert response.ok and 'Fluted vase' in response.text()
    print(phase,'authenticated workspace and saved STL project verified')
