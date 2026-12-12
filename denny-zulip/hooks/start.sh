#!/bin/bash
set -euo pipefail

# Keep the owner password out of the setup process and command arguments.
owner_password=${INITIAL_OWNER_PASSWORD:?Missing owner password}
unset INITIAL_OWNER_PASSWORD
if [[ -n ${ZULIP_SMTP_PASSWORD:-} ]]; then
    export SECRETS_email_password="$ZULIP_SMTP_PASSWORD"
fi
unset ZULIP_SMTP_PASSWORD

# Run the official migrations before provisioning and fail closed on errors.
/sbin/entrypoint.sh app:init
export INITIAL_OWNER_PASSWORD="$owner_password"
su zulip -c '/home/zulip/deployments/current/manage.py shell' < /opt/umbrel/owner.py
unset owner_password INITIAL_OWNER_PASSWORD SECRETS_email_password
unset SECRETS_postgres_password SECRETS_memcached_password SECRETS_rabbitmq_password SECRETS_redis_password

# Same foreground process as the pinned image's app:run after app:init.
unset HOME
tail -F /var/log/zulip/errors.log &
exec supervisord -n -c /etc/supervisor/supervisord.conf -u root
