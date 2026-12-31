def capture(p,mode,shot):
    p.goto('/admin');p.locator('#detector-tab').click()
    p.locator('[name=detector_url]').fill('http://127.0.0.1:18090')
    with p.expect_navigation(wait_until='domcontentloaded',timeout=60000):p.locator('#save').click()
    p.locator('#display-tab').click()
    p.wait_for_function('Number(document.querySelector("#count").textContent)>0 && document.querySelector("#shot").naturalWidth>100',timeout=65000)
    shot('birds');p.locator('#frame-tab').click();shot('frame')
    p.goto('/');p.locator('#collage').wait_for(state='visible',timeout=60000);p.locator('#collage').evaluate('e=>e.decode()');shot('kiosk')
