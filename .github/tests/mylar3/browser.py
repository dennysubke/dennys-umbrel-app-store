from playwright.sync_api import sync_playwright
from scenario import capture
from pathlib import Path
with sync_playwright() as pw:
    b=pw.chromium.launch()
    p=b.new_page(viewport={'width':1440,'height':704},base_url=__import__('os').environ['BASE'])
    Path('shots').mkdir(exist_ok=True)
    try:capture(p)
    except Exception:
        if p.locator('canvas').count() and not p.locator('input').count():p.screenshot(path='shots/diagnostic.png')
        raise
    finally:b.close()
