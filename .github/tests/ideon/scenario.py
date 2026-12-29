import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    first = phase == 'install'
    key = fixture / 'workspace'
    project = 'Aurora'
    if first:
        key.write_text(secrets.token_hex(14) + 'Az7!')
        key.chmod(0o600)
        page.goto('/setup')
        fields = page.locator('form input:visible')
        expect(fields).to_have_count(5)
        for i, value in enumerate(['alex@example.org','alex','Alex Morgan',key.read_text(),key.read_text()]):
            fields.nth(i).fill(value)
        page.locator('form button[type=submit]:visible').click()
        page.wait_for_url('**/login**')
    else:
        page.goto('/login')
    page.locator('form input[type=text]:visible').fill('alex')
    page.locator('form input[type=password]:visible').fill(key.read_text())
    page.locator('form button[type=submit]:visible').click()
    page.wait_for_url('**/home**')
    if first:
        project_id = page.evaluate("""async data => {
            const res = await fetch('/api/projects', {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
            return res.ok ? (await res.json()).id : null;
        }""", dict(name=project, description='Plan a winter expedition to photograph the northern lights.'))
        assert project_id
        (fixture / 'project').write_text(project_id)
    project_id = (fixture / 'project').read_text()
    page.goto('/project/' + project_id)
    expect(page.locator('.react-flow__node').first).to_be_visible()
    assert page.evaluate("""async id => {
        const response = await fetch('/api/projects/' + id);
        return response.ok ? (await response.json()).project.name : null;
    }""", project_id) == project
    if first:
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1500, 'height': 720})
        def shot(n):
            page.mouse.move(2, 2)
            page.wait_for_timeout(2500)
            assert not page.locator('input[type=password]').count()
            page.screenshot(path=path / f'{n}.png', animations='disabled')
        page.keyboard.press('Control+0')
        page.wait_for_timeout(1450)
        page.locator('button[title="Zoom In"]:visible').first.click()
        shot(1)
        page.locator('button.command-palette-hint:visible').first.click()
        page.locator('.add-block-modal').wait_for()
        shot(2)
        for name, description in [('Arctic Field Guide','Identify the constellations above the polar circle.'),('Night Photography','Camera settings, lenses and tripods.'),('Winter Base Camp','Shelters, maps and a packing checklist.')]:
            assert page.evaluate("""async data => (await fetch('/api/projects', {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).ok""", dict(name=name,description=description))
        page.goto('/home')
        shot(3)
