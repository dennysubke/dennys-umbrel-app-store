def capture(p,mode,shot):
    p.locator('body').wait_for()
    try:
        p.locator('#start-demo-btn').wait_for(timeout=15000)
        shot('welcome')
        p.locator('#start-demo-btn').click()
        p.locator('#start-demo-btn').wait_for(state='hidden',timeout=90000)
        p.locator('main:visible, .dashboard:visible, canvas:visible').first.wait_for(timeout=30000)
    finally:
        shot('current')
        print(p.locator('button:visible').all_inner_texts()[:18])
