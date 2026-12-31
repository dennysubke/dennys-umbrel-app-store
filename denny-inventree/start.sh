#!/bin/bash
set -euo pipefail

# The upstream entrypoint has created config.yaml and the data directories.
# Only this service performs migrations. The worker waits for server-health.
cd "$INVENTREE_HOME"
invoke migrate
invoke static
invoke int.clean-settings

# Never recreate a renamed administrator or change an existing password.
python3 "$INVENTREE_BACKEND_DIR/InvenTree/manage.py" shell -v 0 -c '
import os
from django.contrib.auth import get_user_model
users = get_user_model().objects
if not users.exists():
    users.create_superuser("admin", "admin@example.invalid", os.environ["INITIAL_PASSWORD"])
'
unset INITIAL_PASSWORD

exec gunicorn -c ./gunicorn.conf.py InvenTree.wsgi \
  -b "$INVENTREE_WEB_ADDR:$INVENTREE_WEB_PORT" --chdir "$INVENTREE_BACKEND_DIR/InvenTree"
