"""Initialize a fresh Web UI using Deluge's own password implementation."""
import os
from types import SimpleNamespace

from deluge.config import Config
from deluge.ui.web.auth import Auth

os.umask(0o077)
config = Config('web.conf', config_dir='/config', file_version=2)
config['port'] = 8112
Auth._change_password(SimpleNamespace(config=config), os.environ['INITIAL_WEB_PASSWORD'])
# The factory password has already been replaced.
config['first_login'] = False
if not config.save():
    raise SystemExit('Cannot initialize web preferences')
