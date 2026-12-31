from pathlib import Path
import io, sys, zipfile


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


def check_download(original,export):
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(io.BytesIO(original)) as src,zipfile.ZipFile(io.BytesIO(export)) as dst:
        assert dst.testzip() is None
        for path in ('mimetype','story.xhtml','nav.xhtml'):
            assert src.read(path)==dst.read(path)
        opf=ET.fromstring(dst.read('book.opf'))
        assert opf.findtext('.//{http://purl.org/dc/elements/1.1/}title')=='The Brass Lantern'


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=32
    try:
        api=p.request
        assert api.get('/api/auth/setup-needed').json()['setup_needed']==(phase=='install')
        assert api.get('/api/books').status in (401,403)
        p.locator('input[autocomplete=username]').fill('librarian')
        if phase=='install':
            p.locator('input[type=email]').fill('library@example.org')
            for i in range(2):p.locator('input[autocomplete=new-password]').nth(i).fill(password)
        else:
            p.locator('input[autocomplete=current-password]').fill(password)
        p.locator('form button[type=submit]:visible').click()
        p.wait_for_function("()=>!!localStorage.getItem('tome_token')")
        auth={'Authorization':'Bearer '+p.evaluate("localStorage.getItem('tome_token')")}
        assert api.get('/api/auth/me',headers=auth).json()['username']=='librarian'
        data=story()
        if phase=='install':
            response=api.post('/api/books/upload',headers=auth,multipart={'file':{'name':'sample.epub','mimeType':'application/epub+zip','buffer':data}})
            assert response.status==201,response.status
        books=api.get('/api/books',headers=auth).json()
        assert len(books)==1 and books[0]['title']=='The Brass Lantern'
        bid=books[0]['id']
        book=api.get(f'/api/books/{bid}',headers=auth).json()
        fid=book['files'][0]['id']
        url=f'/api/books/{bid}/download/{fid}'
        assert api.get(url).status in (401,403)
        export=api.get(url,headers=auth)
        assert export.status==200
        check_download(data,export.body())
        p.goto(f'/books/{bid}')
        p.locator('h1:visible').filter(has_text='The Brass Lantern').first.wait_for()
        print(phase,'verified sign-in, book details and private EPUB text and metadata')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert]')])
        raise AssertionError('Tome browser check failed') from None
