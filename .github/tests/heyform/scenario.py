import secrets
from playwright.sync_api import expect


queries = {
    "signUp": "mutation signUp($input: SignUpInput!) { signUp(input: $input) }",
    "login": "query login($input: LoginInput!) { login(input: $input) }",
    "createTeam": "mutation createTeam($input: CreateTeamInput!) { createTeam(input: $input) }",
    "teams": "query teams { teams { id projects { id name } } }",
    "createForm": "mutation createForm($input: CreateFormInput!) { createForm(input: $input) }",
    "formDetail": "query formDetail($input: FormDetailInput!) { formDetail(input: $input) { logics draftLogics id name teamId version isDraft canPublish settings { active } drafts { id nextFieldId kind title } } }",
    "updateFormSchemas": "mutation updateFormSchemas($input: UpdateFormSchemasInput!) { updateFormSchemas(input: $input) { version drafts { id nextFieldId kind title } canPublish } }",
    "publishForm": "mutation publishForm($input: UpdateFormSchemasInput!) { publishForm(input: $input) }",
    "openForm": "query openForm($input: OpenFormInput!) { openForm(input: $input) }",
    "completeSubmission": "mutation completeSubmission($input: CompleteSubmissionInput!) { completeSubmission(input: $input) { clientSecret pseudonymId } }",
    "submissions": "query submissions($input: SubmissionsInput!) { submissions(input: $input) { total submissions { id pseudonymId category endAt } } }"
}


def owner(p):
    p.wait_for_function("() => !!localStorage.getItem('HEYFORM_DEVICE_ID')")
    device = p.evaluate("""() => {
        const value = localStorage.getItem('HEYFORM_DEVICE_ID');
        try { return JSON.parse(value) } catch { return value }
    }""")
    assert isinstance(device, str) and len(device) == 12
    return client(p, device)


def client(p, device=None):
    device = device or 'dev_studio_' + secrets.token_hex(5)
    headers = {'Origin': p.evaluate('location.origin'), 'X-Device-Id': device, 'x-anonymous-id': device}
    def call(op, **fields):
        payload = dict(query=queries[op], operationName=op, variables={'input':fields} if fields else {})
        r = p.request.post('/graphql', data=payload, headers=headers)
        if not r.ok or r.json().get('errors'):
            print('request failed:', op, r.status)
            raise AssertionError(op)
        return r.json()['data'][op]
    return call


question = 'Which trail should we hike next?'


def seed(call, pw):
    assert call('signUp', name='Avery Rivers', email='avery@example.com', password=pw)
    team = call('createTeam', name='Summit Club', projectName='Weekend hikes')
    project = next(x['id'] for t in call('teams') if t['id']==team for x in t['projects'] if x['name']=='Weekend hikes')
    form = call('createForm', projectId=project, name='Trail nominations', interactiveMode=1, kind=1)
    fields = [dict(id='f_riverside1', kind='short_text', title=[question], validations={'required':False}),
              dict(id='f_thankyou23', kind='thank_you', title=['See you on the trail!'], validations={'required':False})]
    version = call('formDetail', formId=form)['version']
    updated = call('updateFormSchemas', formId=form, drafts=fields, version=version)
    assert updated['version'] == version+1
    assert call('publishForm', formId=form, drafts=fields, version=updated['version'])
    return team, project, form


def verify(p, phase, fixture, version):
    import sys
    import json
    from pathlib import Path
    step = 'sign in'
    try:
        password = sys.stdin.readline().strip() + 'Xb5!'
        assert len(password) > 36
        expect(p.locator('input[type=email]').first).to_be_visible()
        call = owner(p)
        marker = fixture / 'project.json'
        if phase == 'install':
            step = 'create workspace and publish'
            team, project, form = seed(call, password)
            marker.write_text(json.dumps([team, project, form]))
            step = 'respond'
            respondent = client(p)
            token = respondent('openForm', formId=form)
            respondent('completeSubmission', formId=form, answers={'f_riverside1':'Fern Hollow'}, hiddenFields=[], openToken=token)
        else:
            team, project, form = json.loads(marker.read_text())
            call('login', email='avery@example.com', password=password)
        step = 'read published form and inbox'
        path = f'/workspace/{team}/project/{project}/form/{form}'
        p.goto('/form/'+form, wait_until='domcontentloaded')
        expect(p.locator('body')).to_contain_text(question)
        p.goto(path + '/submissions', wait_until='domcontentloaded')
        expect(p.locator('body')).to_contain_text('Fern Hollow')
        assert call('submissions', formId=form, category='inbox', page=1, limit=30)['total'] == 1
        step = 'CSV export'
        csv = p.request.get('/api/export/submissions', params={'formId':form}, headers={'X-Device-Id':p.evaluate("() => {let id=localStorage.getItem('HEYFORM_DEVICE_ID');try{return JSON.parse(id)}catch{return id}}")})
        assert csv.ok and 'attachment' in csv.headers.get('content-disposition','')
        assert question in csv.text() and 'Fern Hollow' in csv.text()
        print(phase, 'verified form, submission and exported answer')
    except Exception as exc:
        print(phase, step, type(exc).__name__, 'failed at', exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png', mask=[p.locator('input,textarea,pre,code,canvas,svg,img,[role=alert]')])
        raise AssertionError('HeyForm check failed') from None
