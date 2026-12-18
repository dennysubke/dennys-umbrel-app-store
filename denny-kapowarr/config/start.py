"""Add the default library once using Kapowarr's own first-run code."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

os.umask(0o077)
database = Path("/app/db/Kapowarr.db")
if not database.exists():
    from flask import Flask
    from backend.internals.db import close_db, set_db_location, setup_db
    from backend.implementations.root_folders import RootFolders

    # A failed first run must never leave a partially configured database.
    app = Flask(__name__)
    app.teardown_appcontext(close_db)
    with TemporaryDirectory(dir=database.parent) as temp:
        set_db_location(temp)
        with app.app_context():
            setup_db()
            RootFolders().add("/comics")
        os.replace(Path(temp) / database.name, database)

os.execv(sys.executable, [sys.executable, "/app/Kapowarr.py", "--LogFolder", "/app/logs"])
