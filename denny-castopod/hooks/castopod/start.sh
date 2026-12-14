#!/bin/sh
set -eu
cd /app

# Keep the owner password out of process arguments and never log .env.
# The upstream bootstrap prints its contents, so create it before starting s6
# and replace the original s6 bootstrap with a readiness assertion.
if [ -n "${CASTOPOD_PUBLIC_HOST:-}" ]; then
  php -r '
    $host = getenv("CASTOPOD_PUBLIC_HOST");
    if (!filter_var($host, FILTER_VALIDATE_DOMAIN, FILTER_FLAG_HOSTNAME)
        || !str_contains($host, ".") || str_ends_with($host, ".")) {
        fwrite(STDERR, "Set CASTOPOD_PUBLIC_HOST to a DNS hostname without a scheme, port or path.\n"); exit(1);
    }
  '
  CP_BASEURL="https://$CASTOPOD_PUBLIC_HOST"
fi

# Use CodeIgniter environment overrides for user-supplied SMTP credentials.
# They can contain punctuation that would otherwise be parsed as dotenv syntax.
if [ -n "${CP_EMAIL_SMTP_HOST:-}" ]; then
  export email_SMTPHost="$CP_EMAIL_SMTP_HOST" email_SMTPPort="${CP_EMAIL_SMTP_PORT:-587}"
  export email_SMTPUser="${CP_EMAIL_SMTP_USERNAME:-}" email_SMTPPass="${CP_EMAIL_SMTP_PASSWORD:-}"
  export email_fromEmail="${CP_EMAIL_FROM:-}" email_SMTPCrypto="${CP_EMAIL_SMTP_CRYPTO:-tls}"
fi
(
  umask 077
  cat > .env.new <<CONFIG
app.baseURL="$CP_BASEURL"
media.baseURL="$CP_BASEURL"
admin.gateway="cp-admin"
auth.gateway="cp-auth"
analytics.salt="$CP_ANALYTICS_SALT"
cookie.secure=true
session.cookieName="castopod_session"
database.default.hostname="db"
database.default.database="castopod"
database.default.username="castopod"
database.default.password="$CP_DATABASE_PASSWORD"
database.default.DBPrefix="cp_"
cache.handler="redis"
cache.redis.host="cache"
cache.redis.password="$CP_REDIS_PASSWORD"
CONFIG
  chmod 400 .env.new
  mv -f .env.new .env
)
mkdir -p public/media/podcasts public/media/persons public/media/site
php spark castopod:database-update
owner_count() {
  php -r '
    $db = new mysqli("db", "castopod", getenv("CP_DATABASE_PASSWORD"), "castopod");
    echo $db->query("SELECT COUNT(*) FROM cp_users WHERE is_owner = 1")->fetch_row()[0];
  '
}
owners=$(owner_count)
if [ "$owners" = 0 ]; then
  php spark install:init-database
  printf '%s\n' admin admin@castopod.invalid "$INITIAL_PASSWORD" "$INITIAL_PASSWORD" |
    timeout 45 php spark install:create-superadmin >/dev/null
  [ "$(owner_count)" = 1 ] || exit 1
fi
unset INITIAL_PASSWORD

# Only change the owner address on an explicit setting. Shield checks uniqueness.
if [ -n "${CASTOPOD_ADMIN_EMAIL:-}" ]; then
  current=$(php -r '
    $db = new mysqli("db", "castopod", getenv("CP_DATABASE_PASSWORD"), "castopod");
    $q = $db->execute_query("SELECT i.secret FROM cp_users u JOIN cp_auth_identities i ON i.user_id = u.id
        WHERE u.is_owner = 1 AND u.username = ? AND i.type = ?", ["admin", "email_password"]);
    if ($q->num_rows !== 1) exit(1);
    echo $q->fetch_row()[0];
  ')
  if [ "$current" != "$CASTOPOD_ADMIN_EMAIL" ]; then
    php spark shield:user changeemail -n admin --new-email "$CASTOPOD_ADMIN_EMAIL" >/dev/null ||
      echo 'Castopod kept the previous login. Check the administrator email setting.' >&2
  fi
fi
php spark cache:clear
exec docker-php-serversideup-entrypoint /init
