import os
import subprocess
import sys
from pathlib import Path


site = Path('/site')
settings = site / 'conf/settings_local.py'
marker = site / '.initialized'
admin = os.environ.pop('INITIAL_LOGIN')
database = os.environ.pop('DB_PASSWORD')
if not marker.exists():
    if not settings.exists():
        # Only the shipped placeholders and the static directory bind mount may exist.
        for path in site.rglob('*'):
            if path.is_symlink() or str(path.relative_to(site)) not in {'.gitkeep', 'htdocs', 'htdocs/.gitkeep'}:
                raise RuntimeError('Unexpected site contents; restore or inspect the site before retrying')
        # Avoid the upstream shell entrypoint: it traces credentials and uses a fixed password.
        from reviewboard.cmdline.rbsite import main
        domain = os.environ['DOMAIN']
        port = os.environ['SITE_PORT']
        sys.argv = ['rb-site', 'install', '--noinput', '--allow-non-empty-sitedir', '--copy-media',
                    '--admin-user=admin', '--admin-email=admin@example.invalid',
                    '--admin-password=' + admin, '--allowed-host=127.0.0.1',
                    '--allowed-host=' + domain, '--domain-name=' + domain + ':' + port,
                    '--cache-info=memcached:11211', '--cache-type=memcached',
                    '--company=Studio', '--db-host=postgres', '--db-name=reviewboard',
                    '--db-user=reviewboard', '--db-pass=' + database,
                    '--db-type=postgresql', '--web-server-port=' + port,
                    '--web-server-type=apache', str(site)]
        try:
            main()
        except SystemExit as exc:
            if exc.code:
                raise
    settings.chmod(0o600)
    with settings.open('a') as out:
        out.write("\nSECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')\n")
        out.write('SESSION_COOKIE_SECURE = True\nCSRF_COOKIE_SECURE = True\n')
    subprocess.run([sys.executable, '-c', """
import reviewboard.wsgi
from djblets.siteconfig.models import SiteConfiguration
config = SiteConfiguration.objects.get_current()
config.set('site_domain_method', 'https')
config.set('auth_enable_registration', False)
config.set('auth_require_sitewide_login', True)
config.save()
"""], check=True)
    marker.touch()
else:
    subprocess.run(['rb-site', 'upgrade', '--copy-media', str(site)], check=True)
os.execvp('gunicorn', ['gunicorn', '--bind=0.0.0.0:8080', '--timeout=120',
                      '--workers=2', '--threads=4', 'reviewboard.wsgi'])