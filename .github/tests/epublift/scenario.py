from pathlib import Path
import io, zipfile
import xml.etree.ElementTree as ET


def story():
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        def add(path,data):
            z.writestr(zipfile.ZipInfo(path),data)
        add('mimetype','application/epub+zip')
        add('META-INF/container.xml','<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        add('book.opf','<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:a2531b01-f516-43ef-bbdc-e8f87d449513</dc:identifier><dc:title>The Brass Lantern</dc:title><dc:language>en</dc:language><dc:creator>June Hill</dc:creator><meta property="dcterms:modified">2026-01-02T00:00:00Z</meta></metadata><manifest><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/><item id="ch" href="story.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="ch"/></spine></package>')
        def page(title,body):
            return f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>{title}</title></head><body>{body}</body></html>'
        add('nav.xhtml',page('Contents','<nav epub:type="toc"><ol><li><a href="story.xhtml">Harbor</a></li></ol></nav>'))
        add('story.xhtml',page('Harbor','<h1>Harbor</h1><p>When the tide went out, the lantern stayed behind. All night it guided tiny boats across the kitchen floor.</p>'))
    return out.getvalue()


def validate(p,upload):
    p.locator('#file').set_input_files(upload)
    p.get_by_role('button',name='Validate my EPUB').click()
    p.locator('#valClean:visible').wait_for()
    assert '0 error(s)' in p.locator('#valCounts').inner_text()


def verify(p,phase,fixture,version):
    try:
        api=p.request
        assert api.get('/version').json()['version']==version
        upload={'name':'Lantern.epub','mimeType':'application/epub+zip','buffer':story()}
        p.route('https://fonts.googleapis.com/**',lambda r:r.abort())
        p.route('https://fonts.gstatic.com/**',lambda r:r.abort())
        validate(p,upload)
        p.reload()
        p.locator('[data-mode=metadata]').click()
        p.locator('#file').set_input_files(upload)
        title=p.locator('#m_title:visible')
        assert title.input_value()=='The Brass Lantern'
        title.fill('Harbor Lights')
        p.locator('#m_save').click()
        download=p.locator('#m_dl:visible')
        url=download.get_attribute('href')
        assert url.startswith('/download/')
        res=api.get(url)
        assert res.status==200
        with zipfile.ZipFile(io.BytesIO(res.body())) as z:
            assert z.testzip() is None
            assert b'kitchen floor' in z.read('story.xhtml')
            opf=ET.fromstring(z.read('book.opf'))
            assert opf.findtext('.//{http://purl.org/dc/elements/1.1/}title')=='Harbor Lights'
        assert api.get(url).status==404
        print(phase,'validated EPUB in browser and verified private one-time metadata export')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,#m_done,[role=alert]')])
        raise AssertionError('ePubLift browser check failed') from None
