#!/bin/sh
set -eu
umask 077
export NGINX_ENVSUBST_TEMPLATE_DIR=/tmp/templates
mkdir -p "$NGINX_ENVSUBST_TEMPLATE_DIR"

# Umbrel terminates HTTPS. A host-wide HSTS rule here would also affect
# unrelated HTTP apps on every other port of the same Umbrel.
sed '/^add_header Strict-Transport-Security /d' \
  /etc/nginx/snippets/security-headers.conf > /tmp/headers.conf

# Rackula 26.12.2 protects conflict snapshots (POST) as well as PUT and
# DELETE. Keep the token inside nginx, block other browser origins and
# allow device photos up to the API's 5 MiB limit.
template="$NGINX_ENVSUBST_TEMPLATE_DIR/default.conf.template"
sed -e 's|/etc/nginx/snippets/security-headers.conf|/tmp/headers.conf|g' \
    -e 's/^    PUT 1;/    PUT 1; POST 1;/' \
    -e '/^    location \/api\/ {/a\
        client_max_body_size 5m;\
        if ($http_sec_fetch_site ~ "^(cross-site|same-site)$") { return 403; }
' /etc/nginx/templates/default.conf.template > "$template"
grep -q 'PUT 1; POST 1;' "$template"
grep -q 'client_max_body_size 5m;' "$template"
exec /usr/local/bin/docker-entrypoint-wrapper.sh nginx -g 'daemon off;'
