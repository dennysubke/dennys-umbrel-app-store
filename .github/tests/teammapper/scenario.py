import json
from uuid import uuid4
from playwright.sync_api import expect


def chart():
    nodes = []
    def add(name, parent, x, y, color, size=22):
        key = str(uuid4())
        nodes.append(dict(id=key, parent=parent, name=name, coordinates=dict(x=x,y=y),
                          image=dict(src='',size=60), colors=dict(name='#183655',background='#edf4fd',branch=color),
                          font=dict(style='normal',size=size,weight='normal'),link=dict(href=''),
                          locked=False,isRoot=not parent,hidden=False,k=1))
        return key
    root=add('Radio night','',0,0,'',30)
    for topic, color, x, y, a, b in [('Studio','#007f86',-242,-113,'Mixer','Microphones'),
                                      ('Stories','#ee8240',242,-113,'Night trains','City lights'),
                                      ('Guests','#6858cb',-242,113,'Conductor','Baker'),
                                      ('Broadcast','#dc4384',242,113,'Live show','Podcast')]:
        side=add(topic,root,x,y,color,25)
        add(a,side,x*2,y-46,color)
        add(b,side,x*2,y+46,color)
    return nodes


def capture(p, mode, shot):
    p.get_by_text('Create mind map',exact=True).click()
    expect(p.get_by_text('Root node',exact=True)).to_be_visible()
    expect(p.locator('#add-tree-button')).to_be_enabled()
    p.locator('#menu-import').click()
    with p.expect_file_chooser() as fc:
        p.get_by_text('File (.json)',exact=True).click()
    fc.value.set_files(dict(name='Radio.json',mimeType='application/json',buffer=json.dumps(chart()).encode()))
    expect(p.get_by_text('Live show',exact=True)).to_be_visible()
    expect(p.locator('g.node')).to_have_count(13)
    p.mouse.move(20,300)
    shot('plan')
    p.locator('#menu-export').click()
    expect(p.get_by_text('Image (.svg)',exact=True)).to_be_visible()
    shot('export')
    p.keyboard.press('Escape')
    p.get_by_text('Stories',exact=True).click()
    p.locator('input.background-color').click()
    expect(p.locator('color-picker .alpha').first).to_be_visible()
    shot('paint')
    p.locator('.colors-panel .background').dispatch_event('mousedown')
    p.locator('#settings-button').click()
    expect(p.locator('.settings')).to_be_visible()
    shot('settings')
