#!/bin/sh
set -eu
umask 077
mkdir -p "$RELEASE_TMP"
if [ -n "${KEILA_PUBLIC_HOST:-}" ]; then
  case "$KEILA_PUBLIC_HOST" in
    *[!A-Za-z0-9.-]*) echo 'Enter a public hostname without scheme, port or path.' >&2; exit 1 ;;
  esac
  export URL_HOST="$KEILA_PUBLIC_HOST" URL_PORT=443
fi
# The system mailer is mandatory in Keila. With no provider, fail locally
# instead of delivering account messages to an unconfigured relay.
if [ -z "${MAILER_SMTP_HOST:-}" ] || [ -z "${MAILER_SMTP_FROM_EMAIL:-}" ] || [ -z "${MAILER_SMTP_PASSWORD:-}" ]; then
  echo 'System SMTP setup is incomplete. Account email is disabled.' >&2
  unset MAILER_SMTP_PASSWORD MAILER_SMTP_USER
  export MAILER_SMTP_HOST=127.0.0.1 MAILER_SMTP_PORT=1 MAILER_SMTP_AUTH_METHOD=none
  export MAILER_SMTP_FROM_EMAIL=noreply@keila.invalid
else
  export MAILER_SMTP_USER="${MAILER_SMTP_USER:-$MAILER_SMTP_FROM_EMAIL}"
  export MAILER_SMTP_AUTH_METHOD=password
fi
exec /opt/app/bin/keila start
