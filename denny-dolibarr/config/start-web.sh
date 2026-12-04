#!/bin/sh
set -eu

# The upstream entrypoint finishes database initialization before running this command.
test -f /var/www/documents/install.lock
umask 077
printf '*/5 * * * * www-data /usr/local/bin/php /var/www/scripts/cron/cron_run_jobs.php %s firstadmin >/dev/null 2>&1\n' \
  "${DOLI_CRON_KEY:?}" > /etc/cron.d/dolibarr
/usr/sbin/cron
umask 022
exec apache2-foreground
