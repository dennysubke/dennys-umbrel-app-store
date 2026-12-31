from PIL import Image,ImageDraw
from io import BytesIO
from playwright.sync_api import expect

def poster(i):
    im=Image.new('RGB',(800,800),['#ffd462','#e9555a','#155573','#91d3cd','#512f65','#e6ac98'][i]);d=ImageDraw.Draw(im)
    if i==0:
        d.ellipse((135,122,673,660),'#ed6545');d.polygon([(364,176),(198,240),(60,186),(206,93)],'#215446');d.line((380,150,428,70),'#3e2132',22)
    elif i==1:
        d.rectangle((224,445,582,709),'#ffd990');d.ellipse((209,170,594,512),'#eaa4be');d.ellipse((352,94,443,187),'#88182e');d.arc((376,35,542,180),180,276,'#182742',15)
    elif i==2:
        d.polygon([(82,390),(546,84),(546,653)],'#f69439');d.rectangle((540,60,650,686),'#f1dab9');d.ellipse((184,318,370,451),'#df5344')
    elif i==3:
        d.rounded_rectangle((241,109,567,590),118,'#f15658');d.rectangle((248,277,560,418),'#fff3da');d.rounded_rectangle((365,559,431,731),30,'#de9350')
    elif i==4:
        d.chord((68,77,732,732),0,180,'#49b387');d.chord((102,111,698,698),0,180,'#ff746d');d.ellipse((370,487,408,545),'#291936')
    else:
        d.ellipse((117,110,683,675),'#fff0b0');d.ellipse((205,280,463,538),'#ffa331')
    buf=BytesIO();im.save(buf,'PNG');return dict(name=['Orange','Cupcake','Pizza','Ice pop','Melon','Egg'][i]+'.png',mimeType='image/png',buffer=buf.getvalue())

def capture(p,mode,shot):
    p.locator('#dropzone').wait_for()
    shot('file')
    p.locator('#paste-tab').click()
    p.locator('#pasteType').select_option('md')
    p.locator('#pasteText').fill('# Picnic club\n\nSaturday at noon by the old oak tree.\n\n## Packing list\n- Fresh oranges and watermelon\n- A blanket for six\n- Extra napkins for the cupcakes')
    p.locator('#paste-pane.show').wait_for()
    shot('paste')
    p.locator('#file-tab').click()
    p.locator('#file-pane.show').wait_for()
    for i in range(6):
        with p.expect_response(lambda r:r.url.endswith('/api/upload') and r.request.method=='POST') as event:
            p.locator('input.dz-hidden-input').last.set_input_files(poster(i))
        assert event.value.json()['status']=='ok'
    p.goto('/')
    p.locator('#my-uploads-tab').click()
    expect(p.locator('.uploads-select')).to_have_count(6)
    p.locator('#my-uploads-pane.show').wait_for()
    for box in p.locator('.uploads-select').all(): box.check()
    p.locator('#my-uploads-tab').evaluate('e=>e.scrollIntoView()')
    p.wait_for_function('document.querySelectorAll(".uploads-thumb").length===6 && [...document.querySelectorAll(".uploads-thumb")].every(i=>i.naturalWidth>0)')
    shot('collection')
    with p.expect_response(lambda r:r.url.endswith('/api/album')) as event:
        p.locator('#my-uploads-make-album').click()
    album=event.value.json()
    assert album['status']=='ok'
    p.goto('/'+album['hash'])
    p.wait_for_function('document.querySelectorAll(".album-item img").length===6 && [...document.querySelectorAll(".album-item img")].every(i=>i.naturalWidth>0)')
    shot('album')
