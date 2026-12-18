"""Verify the bundled UI through Umbrel without contacting a station or third parties."""
import io
import sys
import wave
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def exercise(context, origin, phase):
    # A finite, decodable WAV fixture keeps the check independent of live streams.
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as audio:
        audio.setparams((1, 1, 8000, 0, 'NONE', ''))
        audio.writeframes(b'\x80' * 8000 * 45)

    demo = phase == 'demo'
    station = 'Jailson Web Rádio' if demo else 'Küste & Jazz'
    stream = 'https://stream.zeno.fm/yn65fsaurfhvv' if demo else 'https://radio.example.org/live.mp3'
    errors = []
    calls = set()
    page = context.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    cors = {'Access-Control-Allow-Origin': '*'}

    def respond(route):
        url = route.request.url
        if url.startswith(origin + '/'):
            return route.continue_()
        host = urlsplit(url).hostname
        calls.add(host)
        if url == stream:
            return route.fulfill(body=buf.getvalue(), content_type='audio/wav', headers=cors)
        if demo and url == 'https://api.zeno.fm/mounts/metadata/subscribe/yn65fsaurfhvv':
            return route.fulfill(content_type='text/event-stream', headers=cors,
                                 body='retry: 60000\ndata: {"streamTitle":"Harbour Band - Northbound"}\n\n')
        if demo and host == 'itunes.apple.com':
            return route.fulfill(json={'results': []}, headers=cors)
        if demo and host == 'api.lyrics.ovh':
            return route.fulfill(json={'lyrics': 'Coastline\n<bridge>'}, headers=cors)
        errors.append(host)
        route.abort()

    page.route('**/*', respond)
    page.goto('/')
    assert page.evaluate('window.isSecureContext && location.origin') == origin
    assert page.evaluate('audio.src') == stream
    expect(page.locator('#radioName')).to_have_text(station)
    if demo:
        expect(page.locator('#currentSong')).to_have_text('Northbound')
        expect(page.locator('#currentArtist')).to_have_text('Harbour Band')
        expect(page.locator('.lyrics')).to_have_attribute('data-toggle', 'modal')
        page.locator('.lyrics').click()
        expect(page.locator('#modalLyrics')).to_be_visible()
        expect(page.locator('#lyric')).to_have_text('Coastline\n<bridge>')
        assert page.locator('#lyric > *').count() == 0
        page.keyboard.press('Escape')
        expect(page.locator('#modalLyrics')).to_be_hidden()
    else:
        expect(page.locator('#currentSong')).to_have_text(station)
        expect(page.locator('.historic')).to_be_hidden()
    if page.evaluate('audio.paused'):
        page.locator('.play-btn').click()
    for _ in range(100):
        if page.evaluate('audio.currentTime > 0.1 && !audio.paused'):
            break
        page.wait_for_timeout(100)
    assert page.evaluate('audio.currentTime > 0.1 && !audio.paused'), errors
    page.locator('.play-btn').click()
    expect(page.locator('#playerButton')).to_have_class('fa fa-play')
    assert page.evaluate('audio.paused')
    page.locator('.volume-toggle').click()
    page.locator('#volume').fill('37')
    expect(page.locator('#volIndicator')).to_have_text('37')
    page.reload()
    expect(page.locator('#volume')).to_have_value('37')
    page.set_viewport_size({'width': 360, 'height': 780})
    expect(page.locator('.play-btn')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if not demo:
        assert calls == {'radio.example.org'}, calls
    assert not errors, errors
    print('Verified', phase, 'station, playback, volume, phone layout and network requests', sorted(calls))


if __name__ == '__main__':
    dashboard = 'https://' + sys.argv[1]
    origin = dashboard + ':18497'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--no-proxy-server'])
        context = browser.new_context(base_url=origin, locale='de-DE', viewport={'width': 1280, 'height': 720})
        api = context.request
        for path in ['/', '/settings.js', '/source.tar.gz']:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + '/trpc/user.login', data={'password': sys.stdin.read().strip()},
                        headers={'Origin': dashboard}).ok
        assert 'no-store' in api.get('/settings.js').headers['cache-control']
        assert api.get('/source.tar.gz').body().startswith(b'\x1f\x8b')
        exercise(context, origin, sys.argv[2])
        browser.close()
