#!/bin/sh
set -eu
cd /opt/postal/app
umask 077
host="${POSTAL_SMTP_HOSTNAME:?Set an SMTP hostname}"
export DNS_MX_RECORDS="$host" DNS_HELO_HOSTNAME="$host" DNS_SPF_INCLUDE="spf.$host" \
       DNS_RETURN_PATH_DOMAIN="rp.$host" DNS_ROUTE_DOMAIN="routes.$host" DNS_TRACK_DOMAIN="track.$host"

if [ "$1" = initialize ]; then
  ruby /opt/umbrel/prepare.rb
  # MariaDB has already created the main database and scoped grants.
  bundle exec rake postal:update
  exec bundle exec ruby /opt/umbrel/admin.rb
fi

if [ ! -e /config/smtp.cert ]; then
  export SMTP_SERVER_TLS_CERTIFICATE_PATH=/config/local.cert SMTP_SERVER_TLS_PRIVATE_KEY_PATH=/config/local.key
fi

case "$1" in
  web) exec bundle exec puma -C config/puma.rb ;;
  smtp) exec bundle exec ruby script/smtp_server.rb ;;
  worker) exec bundle exec ruby script/worker.rb ;;
  *) echo "Unknown Postal service" >&2; exit 1 ;;
esac
