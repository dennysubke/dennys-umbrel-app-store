import subprocess,os,sys,ssl,urllib.request,json,time
from pathlib import Path
lab=Path(sys.argv[1])
opts=dict(stdin=subprocess.DEVNULL,cwd=lab,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
proc=subprocess.Popen([str(lab/'mx/bin/python'),'-m','synapse.app.homeserver','-c','server.yaml'],**opts)
try:
    ca=ssl.create_default_context(cafile=str(lab/'issuer.crt'))
    for _ in range(120):
        if proc.poll() is not None: raise RuntimeError('Synapse stopped')
        try:
            with urllib.request.urlopen('https://localhost:18449/_matrix/client/v3/login',context=ca,timeout=3) as r:
                assert any(f['type']=='m.login.password' for f in json.load(r)['flows'])
                break
        except ConnectionError:time.sleep(.4)
        except urllib.error.URLError as ex:
            if isinstance(ex.reason,ssl.SSLError):raise
            time.sleep(.4)
    else: raise RuntimeError('Synapse timeout')
    subprocess.run([str(lab/'mx/bin/register_new_matrix_user'),'-c','server.yaml','--no-admin','-u','rowan','--exists-ok','--password-file','account','http://127.0.0.1:18448'],check=True,**opts)
    print('Local Synapse ready',flush=True)
    subprocess.run(sys.argv[2:],check=True)
finally:
    proc.terminate();proc.wait(timeout=20)
