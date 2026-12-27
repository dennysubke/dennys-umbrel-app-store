#!/bin/bash
# Keep the release's API and nginx in one container. Run both unprivileged,
# and only start the web listener after securing the initial account.
set -euo pipefail
umask 077
cd /app/receipt-wrangler-api
initial=${INITIAL_PASSWORD:?}
unset INITIAL_PASSWORD
shutdown() {
  trap - TERM INT EXIT
  kill "${api_pid}" ${web_pid:+"$web_pid"} 2>/dev/null || true
  wait || true
}
./api --env prod &
api_pid=$!
trap shutdown EXIT
trap 'exit 0' TERM INT
base=http://127.0.0.1:8081/api
deadline=$((SECONDS + 240))
until curl -fs --max-time 4 "$base/featureConfig/" -o /dev/null; do
  kill -0 "$api_pid"
  (( SECONDS < deadline )) || { echo "API startup timed out" >&2; exit 1; }
  sleep 2
done

# Use the application's own password endpoint. Session cookies live only in
# tmpfs. A retry after a power loss can also confirm the newly set password.
if [[ ! -e data/.umbrel-account-ready ]]; then
  cookies=$(mktemp)
  login() {
    printf '%s' "$1" | perl -MJSON::PP -0777 -ne 'print encode_json({username=>"admin",password=>$_})' |
      curl --max-time 60 -fsS -c "$cookies" -H 'Content-Type: application/json' --data-binary @- "$base/login/" |
      perl -MJSON::PP -0777 -ne 'print decode_json($_)->{claims}{userId}'
  }
  if id=$(login admin) && [[ $id =~ ^[1-9][0-9]*$ ]]; then
    printf '%s' "$initial" | perl -MJSON::PP -0777 -ne 'print encode_json({password=>$_})' |
      curl --max-time 60 -fsS -o /dev/null -b "$cookies" -H 'Content-Type: application/json' \
        --data-binary @- "$base/user/$id/resetPassword"
  fi
  confirmed=$(login "$initial")
  [[ $confirmed =~ ^[1-9][0-9]*$ ]] || { echo "Initial sign-in failed" >&2; exit 1; }
  rm -f "$cookies"
  touch data/.umbrel-account-ready
fi
unset initial

# Retain the release's endpoint mapping, body limits and per-route throttles.
# The Umbrel proxy terminates TLS. nginx needs no privileged port or disk logs.
sed -e 's/listen 80;/listen 8080;/' \
    -e 's/X-Forwarded-Proto \$scheme;/X-Forwarded-Proto https;/' \
    -e 's|http://localhost:8081|http://127.0.0.1:8081|g' \
    /etc/nginx/conf.d/default.conf > /tmp/receipt-server.conf
cat > /tmp/receipt-nginx.conf <<'NGINX'
worker_processes 2;
pid /tmp/receipt-nginx.pid;
error_log stderr warn;
events { worker_connections 512; }
http {
  include /etc/nginx/mime.types;
  default_type application/octet-stream;
  access_log off;
  client_body_temp_path /tmp/body;
  proxy_temp_path /tmp/proxy;
  fastcgi_temp_path /tmp/fcgi;
  uwsgi_temp_path /tmp/uwsgi;
  scgi_temp_path /tmp/scgi;
  proxy_cookie_flags ~ secure;
  include /tmp/receipt-server.conf;
}
NGINX
nginx -e stderr -c /tmp/receipt-nginx.conf -g 'daemon off;' &
web_pid=$!
wait -n || true
echo "Receipt Wrangler stopped unexpectedly" >&2
exit 1
