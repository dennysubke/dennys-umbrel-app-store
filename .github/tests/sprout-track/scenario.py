def verify(page, phase, fixture, version):
    import re
    import urllib.request
    # Read the documented factory PIN for this disposable install only.
    src = 'https://raw.githubusercontent.com/Oak-and-Sprout/sprout-track/77382df83d739fe498382781ca84c82582154af4/README.md'
    with urllib.request.urlopen(src, timeout=20) as response:
        pin = re.search(r'Default PIN: `([0-9]{6})`', response.read().decode()).group(1)
    page.wait_for_url('**/login?setup=true')
    for digit in pin:
        page.get_by_role('button', name=digit, exact=True).click()
    page.locator('.security-go-button').click()
    page.wait_for_url('**/setup')
    page.get_by_placeholder('Enter family name').fill('Meadow')
    assert page.get_by_placeholder('Enter family name').input_value() == 'Meadow'
    page.get_by_role('button', name='Next', exact=True).wait_for()
