def verify(page, phase, fixture, version):
    import re
    import urllib.request
    # Read the documented factory PIN for this disposable install only.
    src = 'https://raw.githubusercontent.com/Oak-and-Sprout/sprout-track/77382df83d739fe498382781ca84c82582154af4/README.md'
    with urllib.request.urlopen(src, timeout=20) as response:
        pin = re.search(r'Default PIN: `([0-9]{6})`', response.read().decode()).group(1)
    page.wait_for_url('**/login?setup=true')
    page.wait_for_load_state('networkidle')
    page.on('response', lambda r: print('Setup HTTP', r.status, r.request.method) if r.status >= 400 else None)
    for digit in pin:
        page.get_by_role('button', name=digit, exact=True).click()
    page.locator('[aria-label="Digits entered: 6"]').wait_for()
    with page.expect_response(lambda r: r.url.endswith('/api/auth') and r.request.method == 'POST') as event:
        page.locator('.security-go-button').click()
    response = event.value
    print('Setup response', response.status)
    if not response.ok:
        raise AssertionError('Setup authentication was not accepted')
    page.wait_for_url('**/setup*', wait_until='domcontentloaded')
    page.get_by_placeholder('Enter family name').fill('Meadow')
    assert page.get_by_placeholder('Enter family name').input_value() == 'Meadow'
    page.get_by_role('button', name='Next', exact=True).wait_for()
