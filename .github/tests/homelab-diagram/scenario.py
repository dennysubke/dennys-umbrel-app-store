from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    assert version == '0.7.0'
    canvas = page.locator('main.canvas-wrap')
    if phase == 'install':
        page.get_by_role('button', name='Load example lab', exact=True).click()
    expect(canvas).to_contain_text('pfSense')
    page.wait_for_function("""async () => {
      const entries = await indexedDB.databases();
      if (!entries.some(e => e.name === 'homelab-diagram')) return false;
      return new Promise(resolve => {
        const req=indexedDB.open('homelab-diagram');
        req.onsuccess=()=>{
          const db=req.result;
          const read=db.transaction('kv').objectStore('kv').get('autosave');
          read.onsuccess=()=>{db.close();resolve(String(read.result).includes('pfSense'))};
        };
      });
    }""")
    page.get_by_role('button',name='Export image',exact=True).click()
    dialog=page.get_by_role('dialog')
    dialog.get_by_role('button',name='PNG',exact=True).click()
    with page.expect_download() as downloaded:
        dialog.get_by_role('button',name='Export PNG',exact=True).click()
    raw=downloaded.value.path().read_bytes()
    assert raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw)>1000
    if dialog.is_visible():
        dialog.get_by_role('button',name='Close',exact=True).click()
    page.get_by_role('button',name='Inventory',exact=True).click()
    expect(page.locator('section.inventory')).to_contain_text('pfSense')
    page.get_by_role('button',name='Diagram',exact=True).click()
    expect(canvas).to_be_visible()
    print(phase,'browser autosave, network canvas, inventory and PNG export verified')
