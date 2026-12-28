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
