#!/bin/sh
set -eu
umask 077

# The data mount already belongs to UID 1000. Skip gosu and run the
# upstream migrations before any worker can open the database.
: "${ADMIN_PASSWORD:?Missing Umbrel password}"
mkdir -p data/uploads
python -m umbrel_may
test -s data/.secret_key
unset ADMIN_PASSWORD
exec gunicorn --bind 0.0.0.0:5050 --workers 2 --threads 4 --timeout 120 --no-control-socket --umask 0077 umbrel_may:app
