#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "SilentSuite check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-silentsuite
fixture="$RUNNER_TEMP/silentsuite"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec silentsuite-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec silentsuite-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13042([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-silentsuite/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  # On a PR the merge commit's first parent contains the published package.
  git archive HEAD^1 -- "$app" | tar -xf - -C "$repo"
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install SilentSuite'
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
       timeout 12 docker exec silentsuite-host umbreld client user.exists.query >/dev/null 2>&1; then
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
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
check_version() {
  local version
  version=$(sed -n 's/^version: "\(.*\)"$/\1/p' "$repo/$app/umbrel-app.yml")
  echo "Checking $app $version on $(uname -m)"
  umbrel apps.list.query | jq -e --arg app "$app" --arg version "$version" \
    'any(.[]; .id == $app and .version == $version)' >/dev/null
}
check_version
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13042 and (.credentials.password | length >= 32)' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n silentsuite-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  local expected="$1"
  for attempt in {1..100}; do
    if host docker inspect "${app}_postgres_1" "${app}_web_1" "${app}_router_1" "${app}_server_1" 2>/dev/null |
        jq -e --arg value "$expected" 'length == 4 and all(.[]; .State.Health.Status == "healthy") and
          (.[3].Config.Env | index("ETEBASE_DISABLE_SIGNUP=" + $value) != null)' >/dev/null &&
        curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 \
          "https://$domain:13042/api/v1/authentication/is_etebase/" -o /dev/null; then
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for SilentSuite" >&2
  return 1
}
verify() {
  for service in postgres web router server; do
    container="${app}_${service}_1"
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.CapDrop | index("ALL") != null) and
      (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  host docker exec "${app}_server_1" sh -ec '
    test "$(id -u)" = 101
    test "$(stat -c %a /data/secret.txt)" = 600
    test "$(stat -c %a /tmp/etebase-server.ini)" = 600
    test "$ETEBASE_DISABLE_DJANGO_ADMIN" = true
    test "${#ETEBASE_REGISTRATION_TOKEN}" = 64
    test "$ETEBASE_OWNER_PASSWORD" != "$ETEBASE_REGISTRATION_TOKEN"
  '
  [[ $(host docker exec "${app}_postgres_1" psql -U silentsuite -d silentsuite -Atc 'SHOW is_superuser') == off ]]
  printf '%s' "$password" | python3 -u .github/tests/silentsuite/browser.py "$domain" "$1" "$fixture"
}

wait_ready false
verify install
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"ETEBASE_DISABLE_SIGNUP","value":"true"}]' >/dev/null
wait_ready true
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  git -C "$repo" rm -qr -- "$app"
  cp -r "$app" "$repo/"
  git -C "$repo" add "$app"
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Update SilentSuite' --allow-empty
  # Refresh the loopback store without waiting for the next polling interval.
  umbrel appStore.removeRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.update.mutate --appId "$app"
  check_version
  wait_ready true
  umbrel apps.details.query --appId "$app" | jq -e --slurpfile before "$fixture/details.json" \
    '.credentials.password == $before[0].credentials.password' >/dev/null
  verify upgrade
fi
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready true
verify restart
echo "Verified SilentSuite on $(uname -m)"
