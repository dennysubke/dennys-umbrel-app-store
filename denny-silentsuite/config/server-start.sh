#!/bin/sh
# Based on SilentSuite's Umbrel startup sequence. Run as the image user.
set -eu
umask 077
cd /app
mkdir -p /data/media /data/static
# Generate the INI on tmpfs, never under the movable data directory.
cat >"$ETEBASE_EASY_CONFIG_PATH" <<INI
[global]
secret_file = /data/secret.txt
debug = false
static_root = /data/static
media_root = /data/media

[allowed_hosts]
allowed_host1 = *

[database]
engine = django.db.backends.postgresql
name = silentsuite
user = silentsuite
password = ${DATABASE_PASSWORD:?}
host = postgres
port = 5432
INI

# Match the required base64url format, including on restarts with enrollment off.
ETEBASE_MFA_ENCRYPTION_KEY="$(python -c 'import base64, os
key = bytes.fromhex(os.environ["MFA_KEY_HEX"])
if len(key) != 32:
    raise SystemExit("Invalid MFA key length")
print(base64.urlsafe_b64encode(key).decode().rstrip("="))')"
export ETEBASE_MFA_ENCRYPTION_KEY
unset DATABASE_PASSWORD MFA_KEY_HEX

python manage.py collectstatic --noinput --verbosity 0
python manage.py migrate --noinput
exec uvicorn etebase_server.asgi:application --host 0.0.0.0 --port 3735 \
  --workers 2 --proxy-headers --forwarded-allow-ips 127.0.0.1 \
  --no-access-log --log-level warning
