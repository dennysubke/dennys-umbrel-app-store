#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "eventletter check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-eventletter
fixture="$RUNNER_TEMP/eventletter"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec eventletter-host "$@"; }
umbrel() { timeout --kill-after=5s 2100 docker exec eventletter-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])5103([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-eventletter/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install EventLetter'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec eventletter-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 5103 and .credentials.username == "admin@eventletter.invalid"' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n eventletter-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

container=${app}_web_1
web() { host docker exec "$container" "$@"; }
ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and .HostConfig.CapDrop == ["ALL"] and
  (.NetworkSettings.Networks | keys == ["denny-eventletter_database", "denny-eventletter_frontend"])' >/dev/null
host docker inspect "${app}_db_1" | jq -e '.[0] |
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-eventletter_database"])' >/dev/null
host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
[[ $(host docker exec "${app}_db_1" psql -U postgres -d eventletter -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='eventletter'") == f ]]
web sh -ec 'test "${#SECRET_KEY_BASE}" -ge 64 && echo persisted > /uploads/ci-marker'
app_password=$(jq -er '.credentials.password | select(length >= 10)' <<< "$details")
echo "::add-mask::$app_password"
check_ui() {
  printf '%s\n' "$app_password" | python3 -u .github/tests/eventletter/browser.py "$domain" "$1" "$fixture"
}
check_ui create

# Add one synthetic participant to the browser-created poll. Use the same
# release and repository as the running server without contacting an SMTP host.
web sh /opt/start.sh eval "$(cat .github/tests/eventletter/guest.exs)" |
  grep '^/p/' > "$fixture/guest"
check_ui answer
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready
web grep -qx persisted /uploads/ci-marker
check_ui restart

# Use reserved names and dummy credentials. Nothing is sent outside CI.
umbrel apps.setSettings.mutate --appId "$app" --environment '[
  {"name":"EVENTLETTER_PUBLIC_HOST","value":"events.example.org"},
  {"name":"MAILER_SMTP_HOST","value":"smtp.invalid"},
  {"name":"MAILER_SMTP_FROM_EMAIL","value":"test@example.org"},
  {"name":"MAILER_SMTP_PASSWORD","value":"disposable-test-only"}
]' >/dev/null
# The mutation can return while the old web container is still healthy.
# Wait for the new settings as well as a successful readiness check.
settings_ready() {
  host docker inspect "$container" 2>/dev/null | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.Config.Env | index("EVENTLETTER_PUBLIC_HOST=events.example.org") != null) and
    (.Config.Env | index("MAILER_SMTP_HOST=smtp.invalid") != null)' >/dev/null
}
for attempt in {1..90}; do
  if settings_ready; then break; fi
  sleep 2
done
settings_ready
web grep -qx persisted /uploads/ci-marker
host docker logs "$container" 2>&1 | grep -F 'Access KeilaWeb.Endpoint at https://events.example.org' >/dev/null
web sh /opt/start.sh eval '
  "events.example.org" = System.fetch_env!("URL_HOST")
  "443" = System.fetch_env!("URL_PORT")
  "test@example.org" = System.fetch_env!("MAILER_SMTP_USER")
  "password" = System.fetch_env!("MAILER_SMTP_AUTH_METHOD")
' >/dev/null
echo "Verified EventLetter on native $(uname -m)"
