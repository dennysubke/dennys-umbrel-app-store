import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

origin = os.environ['BOOKORBIT_ORIGIN']
fixture = Path(os.environ['BOOKORBIT_FIXTURE'])
expected = Path(os.environ['BOOKORBIT_PDF']).read_bytes()
account = {'username': 'reader', 'password': 'BookOrbitFixture9'}


def api(path, body=None, headers=None, raw=False):
    request = Request(origin + '/api/v1/' + path,
                      data=json.dumps(body).encode() if body is not None else None,
                      headers={'Content-Type': 'application/json', **(headers or {})})
    with urlopen(request, timeout=15) as response:
        return response.read() if raw else json.load(response)


if sys.argv[1] == 'setup':
    assert api('auth/setup-status')['needsSetup']
    setup = {**account, 'name': 'Library Reader', 'email': 'reader@example.org'}
    try:
        api('auth/setup', setup)
    except HTTPError as error:
        assert error.code in (401, 403), error.code
    else:
        raise AssertionError('The setup token was not required')
    api('auth/setup', setup, {'x-setup-token': (fixture / 'setup-token').read_text().strip()})

assert not api('auth/setup-status')['needsSetup']
session = api('auth/login', account)
headers = {'Authorization': 'Bearer ' + session['accessToken']}
assert api('auth/me', headers=headers)['username'] == 'reader'
if sys.argv[1] == 'setup':
    library = api('libraries', {'name': 'Reading shelf', 'icon': 'book', 'folders': ['/books']}, headers)
    (fixture / 'library-id').write_text(str(library['id']))
library_id = (fixture / 'library-id').read_text()
assert api('libraries/' + library_id, headers=headers)['name'] == 'Reading shelf'
for attempt in range(90):
    books = api('libraries/' + library_id + '/books', {}, headers)['items']
    if books:
        break
    time.sleep(1)
else:
    raise AssertionError('The library scan did not find the PDF')
files = api('books/' + str(books[0]['id']), headers=headers)['files']
file = next(item for item in files if item['filename'] == 'orbit.pdf')
assert api(f"books/files/{file['id']}/serve", headers=headers, raw=True) == expected
print('The reader account can open the scanned PDF:', sys.argv[1])
