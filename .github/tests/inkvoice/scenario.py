from browser import launch, sync_playwright

with sync_playwright() as p:
    b = launch(p)
    page = b.new_page(locale='en-US')
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith('http://127.0.0.1:6951/') else route.abort())
    page.goto('http://127.0.0.1:6951/')
    page.locator('input[type=password]:visible').first.wait_for(timeout=45000)
    print(page.locator('input,button').evaluate_all('(els)=>els.map(e=>[e.type,e.name,e.id,e.placeholder,e.innerText.slice(0,40)])'))
    b.close()
