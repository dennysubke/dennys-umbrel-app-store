import os,secrets
from pathlib import Path
from argon2 import PasswordHasher
os.umask(0o077)
root=Path('/etc/motioneye')
settings=root/'motioneye.conf'
main=root/'motion.conf'
pw=os.environ.pop('FRAME_OWNER')
if not settings.exists():
    with open('/etc/motioneye.conf.sample') as src,settings.open('x') as out:
        for line in src:
            if line.startswith(('log_path ','run_path ','log_level ')):continue
            out.write(line)
        out.write('\nrun_path /tmp/run\nlog_path /tmp/log\nserver_name Alpine Lodge\nlog_level warning\n')
for folder in ('/tmp/run','/tmp/log'):
    Path(folder).mkdir(exist_ok=True)
if not main.exists():
    hasher=PasswordHasher()
    text='# @admin_username admin\n# @admin_password '+hasher.hash(pw)+'\n# @normal_username user\n# @normal_password '+hasher.hash(secrets.token_hex(32))+'\n'
    tmp=root/'.init-motion'
    tmp.write_text(text)
    tmp.replace(main)
if not main.stat().st_size:raise SystemExit('Empty camera configuration')
os.execv('/usr/local/bin/meyectl',['meyectl','startserver','-c',str(settings)])
