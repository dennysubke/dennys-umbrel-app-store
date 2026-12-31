#!/bin/bash
set -euo pipefail

# The upstream entrypoint has created config.yaml and the data directories.
# Only this service performs migrations. The worker waits for server-health.
cd "$INVENTREE_HOME"
invoke migrate
invoke static
invoke int.clean-settings

# InvenTree treats "shell" as read-only and skips the user profile hooks.
# Query there, then use Django's dedicated command only on an empty install.
manage="$INVENTREE_BACKEND_DIR/InvenTree/manage.py"
state=$(python3 "$manage" shell -v 0 -c '
from django.contrib.auth import get_user_model
print("existing" if get_user_model().objects.exists() else "empty")
' | tail -n 1)
case "$state" in
  empty)
    DJANGO_SUPERUSER_PASSWORD="$INITIAL_PASSWORD" python3 "$manage" createsuperuser \
      --noinput --username admin --email admin@example.invalid
    ;;
  existing) ;; # Preserve password changes and renamed accounts.
  *) echo "Unable to determine initial InvenTree user state" >&2; exit 1 ;;
esac
unset INITIAL_PASSWORD

exec gunicorn -c ./gunicorn.conf.py InvenTree.wsgi \
  -b "$INVENTREE_WEB_ADDR:$INVENTREE_WEB_PORT" --chdir "$INVENTREE_BACKEND_DIR/InvenTree"
