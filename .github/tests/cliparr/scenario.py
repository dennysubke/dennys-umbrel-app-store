import re
def capture(p,mode,shot):
    p.set_default_timeout(20000)
    def btn(name):return p.get_by_role('button',name=name,exact=True)
    def ready(name):
        p.mouse.move(8,10)
        p.evaluate("() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve())))")
        shot(name)
    try:
        btn('Open Video').click();ready('picker')
        dlg=p.get_by_role('dialog')
        dlg.locator('input[type=file]').set_input_files('Ridge.webm')
        dlg.wait_for(state='hidden')
        btn('Export').wait_for()
        p.wait_for_function("document.querySelector('video')?.readyState >= 2 || document.querySelector('canvas')?.width>100")
        ready('edit')
        btn('Export').click();dlg.wait_for();ready('format')
        print('dialog',dlg.get_by_role('button').all_inner_texts()[:20]);dlg.press('Escape');dlg.wait_for(state='hidden')
        btn('Crop video').click()
        p.locator('cropper-canvas').wait_for();ready('crop')
    finally:
        print(p.locator('button:visible').all_inner_texts()[:24]);shot('end')
