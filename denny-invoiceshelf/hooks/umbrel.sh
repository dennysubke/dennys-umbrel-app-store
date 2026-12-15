#!/bin/sh
# Sourced by the upstream image after its SQLite and application key setup.
set -eu
cd /var/www/html
test -s storage/app/.app_key
mkdir -p storage/fonts
# InvoiceShelf checks these three modes during setup. The storage mount is 0700.
chmod 0775 storage/framework storage/logs bootstrap/cache
chmod 0600 .env storage/app/.app_key "$DB_DATABASE"

# The Umbrel proxy terminates TLS. Pass only the configured LAN origin to PHP.
# A host-wide HSTS policy here would also affect unrelated apps on other ports.
authority=${APP_URL#https://}
case "$authority" in
  *[!A-Za-z0-9.:-]*|'') exit 1 ;;
esac
sed -i '/^add_header Strict-Transport-Security/d' /etc/nginx/server-opts.d/security.conf
sed -i -e '/^fastcgi_param  HTTPS /d' -e '/^fastcgi_param  SERVER_PORT /d' \
       -e '/^fastcgi_param  HTTP_HOST /d' -e '/^fastcgi_param  REQUEST_SCHEME /d' /etc/nginx/fastcgi_params
cat >> /etc/nginx/fastcgi_params <<PARAMS
fastcgi_param  HTTPS on;
fastcgi_param  SERVER_PORT ${authority##*:};
fastcgi_param  HTTP_HOST $authority;
fastcgi_param  REQUEST_SCHEME https;
PARAMS

# 2.4.9 wraps a complete HTTP response in a second response, prefixing
# on-demand PDF files with HTTP headers. Pass raw document bytes instead.
trait=app/Traits/GeneratesPdfTrait.php
if grep -Fq 'response()->make($pdf->stream(), 200,' "$trait"; then
  sed -i 's/response()->make($pdf->stream(), 200,/response()->make($pdf->output(), 200,/' "$trait"
  php -l "$trait" >/dev/null
fi
