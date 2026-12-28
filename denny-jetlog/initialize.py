import contextlib
import os
import tempfile
from pathlib import Path

root = Path(os.environ['DATA_PATH'])
file = root / 'jetlog.db'
os.umask(0o077)
password = os.environ.pop('JETLOG_INITIAL_PASSWORD')
if not file.exists():
    # Initialize privately; never serve the upstream default account.
    with tempfile.TemporaryDirectory(dir=root) as work:
        os.environ['DATA_PATH'] = work
        with open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet):
            from server.database import database
        from server.auth.utils import hash_password
        db = database.connection
        with db:
            changed = db.execute('UPDATE users SET password_hash=? WHERE username=? AND is_admin=1',
                                 (hash_password(password), 'admin'))
            if changed.rowcount != 1:
                raise RuntimeError('Initial account not found')
        db.close()
        os.link(Path(work) / file.name, file)
        os.environ['DATA_PATH'] = str(root)
os.execv('/entrypoint.sh', ['/entrypoint.sh'])
