"""Configure the first local administrator before Shelfmark accepts connections."""
import os
from pathlib import Path

os.umask(0o077)
plugins = Path("/config/plugins")
# The presence of Shelfmark's own security settings marks completed setup.
# Respect later password, role, policy and authentication changes.
if (plugins / "security.json").exists():
    raise SystemExit(0)

from werkzeug.security import generate_password_hash
from shelfmark.core.settings_registry import save_config_file
from shelfmark.core.user_db import UserDB, get_users_db_path

db = UserDB(get_users_db_path())
db.initialize()
if not db.list_users():
    db.create_user(
        username="admin",
        password_hash=generate_password_hash(os.environ["INITIAL_PASSWORD"]),
        role="admin",
    )
if not db.has_admin_with_password():
    raise SystemExit("Local login needs an existing administrator with a password.")

# Readers can submit requests before the owner connects any release sources.
if not (plugins / "users.json").exists():
    if not save_config_file("users", {
        "REQUESTS_ENABLED": True,
        "REQUEST_POLICY_DEFAULT_EBOOK": "request_book",
        "REQUEST_POLICY_DEFAULT_AUDIOBOOK": "request_book",
    }):
        raise SystemExit("Could not save request settings.")
if not save_config_file("security", {"AUTH_METHOD": "builtin"}):
    raise SystemExit("Could not enable local login.")
