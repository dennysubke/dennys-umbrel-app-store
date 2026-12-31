def capture(p,mode,shot):
    p.locator('body').wait_for()
    try:
        p.locator('button:visible, a:visible').first.wait_for(timeout=20000)
        shot('initial')
        p.get_by_text('Tawny Owl',exact=False).first.wait_for(timeout=80000)
    except Exception:
        print('No species text yet')
    shot('home')
    print(p.locator('a:visible').evaluate_all('(links)=>links.slice(0,30).map(a=>a.pathname)'))
    print(p.locator('button:visible').all_inner_texts()[:18])
