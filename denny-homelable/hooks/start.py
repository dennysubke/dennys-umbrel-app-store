"""Supply the bcrypt hash expected by Homelable without writing a .env file."""
import os

import bcrypt

os.umask(0o077)
password = os.environ.pop("UMBREL_PASSWORD").encode()
if not 1 <= len(password) <= 72:
    raise SystemExit("Expected a non-empty Umbrel password of at most 72 bytes")
os.environ["AUTH_PASSWORD_HASH"] = bcrypt.hashpw(password, bcrypt.gensalt()).decode()
os.execvp("uvicorn", ["uvicorn", "app.main:app", "--host", "0.0.0.0",
                      "--port", "8000", "--no-access-log"])
