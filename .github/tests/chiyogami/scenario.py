from urllib.parse import urlsplit


def verify(page, phase, fixture, version):
    note = """# The paper studio

## Saturday workshop

Fold a square sheet into a crane, then unfold it to study the creases.

- Pick a two-tone sheet of paper
- Bring the opposite corners together
- Press gently along the diagonal

## Materials

| Paper | Size | Sheets |
| --- | --- | --- |
| Indigo | 15 cm | 12 |
| Coral | 20 cm | 6 |
| Pearl | 10 cm | 8 |
"""
    record = fixture / 'sample-path'
    assert page.request.get('/health').json()['db_status'] == 'ok'
    if phase == 'install':
        page.fill('#paste-content', note)
        page.select_option('#visibility', label='Unlisted')
        page.click('#create-paste')
        page.wait_for_url('**/paste/*')
        record.write_text(urlsplit(page.url).path)
    else:
        page.goto(record.read_text())
    assert 'Saturday workshop' in page.locator('#paste-content').text_content()
    if phase == 'restart':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size(dict(width=1600, height=820))
        def shot(n):
            page.wait_for_timeout(900)
            page.screenshot(path=path / f'{n}.png')
        shot(2)
        page.goto('/')
        page.fill('#paste-content', note)
        page.select_option('#visibility', label='Unlisted')
        page.mouse.click(4,4)
        shot(1)
        page.locator('.logo').screenshot(path=path / 'word.png')
        page.fill('#paste-content', """from itertools import cycle


def paper_chain(colors, length):
    palette = cycle(colors)
    return [next(palette) for _ in range(length)]


colors = ['Indigo', 'Coral', 'Pearl']
for position, color in enumerate(paper_chain(colors, 12), start=1):
    print(f'{position:02d}   {color}')""")
        page.click('#create-paste')
        page.wait_for_url('**/paste/*')
        shot(3)
