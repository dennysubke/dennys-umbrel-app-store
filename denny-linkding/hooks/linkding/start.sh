#!/bin/sh
set -eu
umask 027

# Run the upstream command once, never reinstating an admin that was renamed
# or removed. Importing an existing database must not add another account.
if [ ! -f data/.provisioned ]; then
    python manage.py migrate --noinput
    LD_SUPERUSER_NAME=admin LD_SUPERUSER_PASSWORD="${INITIAL_PASSWORD:?}" \
        python manage.py shell -c '
from django.contrib.auth import get_user_model
from django.core.management import call_command
if not get_user_model().objects.exists():
    call_command("create_initial_superuser")
'
    touch data/.provisioned
fi
unset INITIAL_PASSWORD
exec bash -e ./bootstrap.sh
