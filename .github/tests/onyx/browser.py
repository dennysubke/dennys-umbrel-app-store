"""Exercise the installed app through Umbrel's HTTPS proxy using synthetic data."""
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

domain, phase = sys.argv[1:]
password, owner = sys.stdin.read().splitlines()
origin = f"https://{domain}:18898"
dashboard = f"https://{domain}"
email = "alex@example.com"
project = "Coastal survey"
files = {
    "Field notes.txt": b"Lighthouse field crew, Saturday. Meet at North Pier at 07:30. Photograph all six markers before high tide.",
    "Equipment list.txt": b"Bring spare batteries and a waterproof notebook.",
    "Tide report.txt": b"Saturday high tide is at 11:15. Return to the harbour for a debrief by 11:00.",
}
out = Path(os.environ["RUNNER_TEMP"]) / "onyx-ui"
out.mkdir(exist_ok=True)


def checked(response):
    print(response.url.split('?')[0].replace(origin, ''), response.status)
    assert response.ok, response.status
    return response


def screenshot(name, path, width=1240, height=800):
    page.set_viewport_size(dict(width=width, height=height))
    page.goto(path, wait_until='domcontentloaded')
    page.wait_for_timeout(2300)
    page.evaluate('document.fonts.ready')
    assert page.evaluate('window.isSecureContext && location.origin') == origin
    assert '/auth/' not in page.url
    page.screenshot(path=out / (name + '.png'), animations='disabled')


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, device_scale_factor=2, color_scheme="light",
                                  locale="en-US", viewport={"width": 1240, "height": 800})
    api = context.request
    for route in ['/', '/api/health', '/api/me', '/api/user/projects']:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    checked(api.get('/api/health'))
    if phase == 'install':
        checked(api.post('/api/auth/register', data=dict(email=email, username=email, password=owner)))
    checked(api.post('/api/auth/login', form=dict(username=email, password=owner)))
    assert checked(api.get('/api/me')).json()['email'] == email
    page = context.new_page()
    page.set_default_timeout(45000)
    if phase == 'install':
        checked(api.patch('/api/user/personalization', data={'name': 'Alex'}))
        screenshot('setup', '/admin/ai-providers')
        model = 'local-demo'
        provider = checked(api.put('/api/admin/llm/provider?is_creation=true', data=dict(
            name='Local demo', provider='openai_compatible', api_key='ci-fixture',
            api_base='http://127.0.0.1:8971/v1', api_key_changed=True, is_public=True,
            groups=[], personas=[], model_configurations=[dict(
                name=model, display_name='Local demo', is_enabled=True, max_input_tokens=32768)]
        ))).json()
        checked(api.post('/api/admin/llm/default', data=dict(provider_id=provider['id'], model_name=model)))
        pid = checked(api.post('/api/user/projects/create', params={'name': project})).json()['id']
        checked(api.post(f'/api/user/projects/{pid}/instructions', data={
            'instructions': 'Use the field notes. List times in local time and flag any missing equipment.'}))
        for name, data in files.items():
            reply = checked(api.post('/api/user/projects/file/upload', multipart={
                'project_id': str(pid), 'files': dict(name=name, mimeType='text/plain', buffer=data)})).json()
            assert len(reply['user_files']) == 1 and not reply['rejected_files']
        source = checked(api.post('/api/manage/admin/connector/file/upload', multipart={
            'files': dict(name='Harbour guide.txt', mimeType='text/plain',
                          buffer=b'The Sandpiper observation point is at North Pier. Look for the lighthouse.')})).json()
        checked(api.post('/api/manage/admin/connector-with-mock-credential', data={
            'name': 'Survey archive', 'source': 'file', 'input_type': 'load_state',
            'connector_specific_config': {'file_locations': source['file_paths'],
                'file_names': source['file_names'], 'zip_metadata_file_id': None},
            'refresh_freq': None, 'prune_freq': None, 'indexing_start': None,
            'access_type': 'public', 'groups': []}))
        for name, desc, instructions in [
            ('Field assistant', 'Turn survey notes into a checklist for the crew.',
             'Group tasks by location and list the equipment you need at each stop.'),
            ('Research editor', 'Review field reports for missing sources and dates.',
             'Identify observations without a date and flag claims that need a source.'),
            ('Trip planner', 'Plan a coastal route around the tides.',
             'Use the tide report to plan our stops along the coast. Include walking times, '
             'a packing list and the return time for the harbour.')]:
            agent = checked(api.post('/api/persona', data=dict(
                name=name, description=desc, system_prompt=instructions, task_prompt='',
                datetime_aware=True, document_set_ids=[], is_public=False,
                users=[], groups=[], tool_ids=[], integrations=[]))).json()
        screenshot('connectors', '/admin/connectors', 1390, 960)
        screenshot('agents', '/app/agents', 1190, 800)
        screenshot('edit', f"/app/agents/edit/{agent['id']}", 1150, 880)
        screenshot('home', '/app', 1100, 740)
        screenshot('providers', '/admin/ai-providers', 1400, 960)
    projects = checked(api.get('/api/user/projects')).json()
    pid = next(p['id'] for p in projects if p['name'] == project)
    for _ in range(90):
        rows = api.get(f'/api/user/projects/files/{pid}').json()
        assert {row['name'] for row in rows} == set(files)
        status = {row['status'] for row in rows}
        if status == {'COMPLETED'}:
            break
        assert 'FAILED' not in status, status
        time.sleep(3)
    else:
        raise RuntimeError(f'File processing timed out: {status}')
    for row in rows:
        download = checked(api.get('/api/chat/file/' + row['file_id']))
        assert download.body() == files[row['name']]
    print('Project files processed and downloaded byte-for-byte')
    screenshot(phase, f'/app?projectId={pid}', 1140, 800)
    page.get_by_text(project, exact=True).first.wait_for()
    if phase == 'install':
        session = checked(api.post('/api/chat/create-chat-session', data=dict(
            persona_id=0, description='Saturday field plan', project_id=pid))).json()['chat_session_id']
        (out / 'session').write_text(session)
        stream = checked(api.post('/api/chat/send-chat-message', data=dict(
            chat_session_id=session, message='What do we need for Saturday’s survey?',
            parent_message_id=None, stream=True), timeout=120000))
        print('Chat stream size', len(stream.body()))
    session = (out / 'session').read_text()
    screenshot('chat-' + phase, f'/app?chatId={session}', 1100, 740)
    page.get_by_text('North Pier', exact=False).first.wait_for(timeout=15000)
    print('Chat answer verified in the UI')
    for _ in range(100):
        result = api.post('/api/admin/search', data={'query': 'Sandpiper', 'filters': {}})
        if result.ok and 'Sandpiper' in result.text():
            break
        time.sleep(3)
    else:
        raise RuntimeError(f'File connector search failed, HTTP {result.status}')
    print('File connector indexed, OpenSearch retrieved the document')
    if phase == 'install':
        screenshot('index', '/admin/indexing-status', 1440, 900)
    browser.close()
