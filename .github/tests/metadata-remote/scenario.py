"""Write a real ID3 title into a disposable silent WAV and read it after restart."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    expect(page).to_have_title('mdrm')
    page.get_by_text('Marsh.wav', exact=False).first.wait_for()
    endpoint = '/metadata/Marsh.wav'
    api = page.request
    if phase == 'install':
        assert api.get(endpoint).json().get('title') != 'Marsh birds'
        assert api.post(endpoint, data={'title': 'Marsh birds'}).ok
    assert api.get(endpoint).json()['standard_fields']['title'] == 'Marsh birds'
    audio = api.get('/stream/Marsh.wav')
    assert audio.ok and audio.body().startswith(b'RIFF') and b'ID3' in audio.body()
