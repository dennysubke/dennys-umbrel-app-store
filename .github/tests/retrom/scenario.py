def capture(p,mode,shot):
    p.locator('body').wait_for()
    try: p.locator('button:visible').first.wait_for(timeout=15000)
    finally: shot('start')
    print(p.locator('button:visible').all_inner_texts()[:16])
