from playwright.sync_api import sync_playwright,expect
from browser import launch

def mix(page,shot):
    page.locator('astro-island:not([ssr]) [aria-label="Waves sound"]').wait_for()
    for label in ('Waves','Campfire'):
        page.locator('[aria-label="'+label+' sound"]').press('Enter')
        page.locator('[aria-label="Oscillate '+label+' volume"]').wait_for()
    page.locator('[aria-label="Oscillate Waves volume"]').click()
    page.locator('[aria-label="Waves sound"]').evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
    page.evaluate('document.fonts.ready')
    page.wait_for_function("""() => {
      const el=document.querySelector('[aria-label="Waves sound"]');
      const y=el.getBoundingClientRect().top;
      if(y>215 && y<355)return true;
      window.scrollBy({top:y-275,behavior:'instant'});return false;
    }""")
    shot('coast')
    save=page.locator('[aria-label="Save current mix"]')
    save.click()
    field=page.get_by_placeholder('Name this mix')
    field.fill('Bonfire by the sea')
    page.get_by_role('button',name='Save',exact=True).click()
    field.wait_for(state='hidden')
    page.wait_for_function("localStorage.getItem('moodist-presets')?.includes('Bonfire by the sea')")
    save.click()
    page.locator('input[placeholder="Untitled"][value="Bonfire by the sea"]').wait_for()
    page.get_by_text('Mix saved.',exact=True).wait_for(state='hidden')
    shot('presets')
    page.keyboard.press('Escape')
    field.wait_for(state='hidden')
    page.locator('[aria-label="Menu"]').click()
    page.locator('[aria-label="Countdown Timer"]').click()
    page.locator('#countdown-minutes').fill('25')
    shot('timer')

with sync_playwright() as pw:
    b=launch(pw)
    base='http://127.0.0.1:6729/'
    page=b.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
    def shot(name):
        page.mouse.move(2,2)
        page.evaluate('document.fonts.ready')
        page.wait_for_function("document.getAnimations().every(a=>a.playState!=='running'||a.effect.getTiming().iterations===Infinity)",timeout=6000)
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    try:
        page.goto(base)
        mix(page,shot)
        page.reload()
        page.wait_for_function("localStorage.getItem('moodist-presets')?.includes('Bonfire by the sea')")
    except Exception:
        page.screenshot(path='screens/error.png')
        raise
    finally:b.close()
