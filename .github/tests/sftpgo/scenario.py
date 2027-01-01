import base64
import hashlib
import hmac
import paramiko
from urllib.parse import urlparse
from playwright.sync_api import expect


def login(page, area, username, password):
    page.goto('/web/'+area+'/login')
    page.locator('input[name=username]').fill(username)
    page.locator('input[name=password]').fill(password)
    page.locator('#sign_in_submit').click()
    page.wait_for_url('**/web/'+area+('/users*' if area=='admin' else '/files*'))


def verify(page, phase, fixture, version):
    import sys
    admin, owner, public = [sys.stdin.readline().strip() for _ in range(3)]
    user = 'river'
    password = hmac.new(owner.encode(), b'isolated transfer', hashlib.sha256).hexdigest()
    host = urlparse(page.url).hostname
    login(page, 'admin', 'manager', admin)
    if phase == 'install':
        auth = base64.b64encode(('manager:'+admin).encode()).decode()
        token = page.request.get('/api/v2/token',headers={'Authorization':'Basic '+auth})
        assert token.ok
        result = page.request.post('/api/v2/users',headers={'Authorization':'Bearer '+token.json()['access_token']},data=dict(username=user,password=password,status=1,home_dir='/srv/sftpgo/data/river',permissions={'/':['*']}))
        assert result.status == 201
        (fixture/'public-host').write_text(public)
    assert (fixture/'public-host').read_text() == public
    page.reload()
    expect(page.get_by_text(user,exact=True).first).to_be_visible()
    key=paramiko.Ed25519Key(data=base64.b64decode(public.split()[1]))
    with paramiko.SSHClient() as client:
        client.get_host_keys().add('['+host+']:6919',key.get_name(),key)
        client.connect(host,port=6919,username=user,password=password,allow_agent=False,look_for_keys=False,timeout=15,auth_timeout=15)
        with client.open_sftp() as files:
            if phase == 'install':
                with files.open('proof.txt','wb') as out:
                    out.write(b'isolated file transfer')
            with files.open('proof.txt','rb') as src:
                assert src.read()==b'isolated file transfer'
    login(page, 'client', user, password)
    expect(page.get_by_text('proof.txt',exact=True).first).to_be_visible()
