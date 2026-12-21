#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Dawarich check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-dawarich
fixture="$RUNNER_TEMP/dawarich"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec dawarich-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec dawarich-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])8955([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-dawarich/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
if [[ $SCENARIO == upgrade ]]; then
  # The previous PostGIS image only supported x86-64.
  rm -f "$repo/$app/exports.sh"
  for file in docker-compose.yml umbrel-app.yml; do
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/de60c7d16c165a59b64ecdf96cff3ce569c0b414/$app/$file" -o "$repo/$app/$file"
  done
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Dawarich'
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
       timeout 12 docker exec dawarich-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    host journalctl -u umbrel --no-pager -n 40 | grep -Eiv 'password|secret|token|key|authorization' | cut -c1-220 || true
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
  echo "Installing $app ($SCENARIO) on $(uname -m), attempt $attempt"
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

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n dawarich-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(openssl rand -hex 18)
echo "::add-mask::$password"
echo "::add-mask::$admin"
web="${app}_app_1"
db="${app}_db_1"
sql() { host docker exec "$db" psql -U postgres -d dawarich_development -Atc "$1"; }
wait_ready() {
  local state
  for attempt in {1..120}; do
    state=$(host docker inspect -f '{{.State.Health.Status}} {{.RestartCount}}' "$web" 2>/dev/null || true)
    if [[ $state == healthy* ]]; then return 0; fi
    if [[ $state == *" 3" ]]; then break; fi
    sleep 3
  done
  echo "Timed out waiting for $web ($state)" >&2
  return 1
}
if [[ $SCENARIO == upgrade ]]; then
  wait_ready
  echo 'Recording a location and a storage marker on 0.30.8'
  token=$(sql 'SELECT api_key FROM users LIMIT 1')
  test -n "$token"
  echo "::add-mask::$token"
  printf '%s' "$token" > "$fixture/key"
  host docker exec "$web" sh -ec 'echo preserved > /var/app/storage/ci-marker'
  curl -fsS -H "Authorization: Bearer $token" -H 'Content-Type: application/json' \
    -d '{"locations":[{"type":"Feature","geometry":{"type":"Point","coordinates":[13.38,52.51]},"properties":{"timestamp":"2026-01-02T03:04:05Z","device_id":"Test","horizontal_accuracy":4}}]}' \
    'http://127.0.0.1:8955/api/v1/points' | jq -e '.data | length == 1'
  test "$(sql 'SELECT count(*) FROM points')" = 1

  # Simulate the repository refresh in the disposable host, then use
  # Umbrel's regular update path, including the stop and data-root hooks.
  cp -r "$app" "$repo/"
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Update Dawarich'
  store=$(host sh -ec 'echo /home/umbrel/umbrel/app-stores/*/denny-dawarich')
  [[ $store == /home/umbrel/umbrel/app-stores/*/denny-dawarich && $store != *'*'* ]]
  # umbrelOS mounts its store inside the running host's mount namespace.
  tar -C "$app" -cf - docker-compose.yml umbrel-app.yml exports.sh |
    docker exec -i dawarich-host tar -C "$store" -xf -
  host test -s "$store/exports.sh"
  umbrel apps.update.mutate --appId "$app" >/dev/null
  echo 'Umbrel finished the update'
fi

details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 8955' <<< "$details" >/dev/null
EXPECTED_VERSION=$(sed -n 's/^version: "\(.*\)"$/\1/p' "$app/umbrel-app.yml")
# Umbrel package revisions do not change the upstream server version.
EXPECTED_VERSION=${EXPECTED_VERSION%-patch.*}
test -n "$EXPECTED_VERSION"
export EXPECTED_VERSION
for phase in initial restarted; do
  wait_ready
  for service in app db redis; do
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker exec "$web" sh -ec 'grep -q "^Uid:[[:space:]]*1000" /proc/1/status && test "${#SECRET_KEY_BASE}" -ge 64 && printf %s "$SECRET_KEY_BASE" | sha256sum' > "$fixture/secret-$phase"
  cmp "$fixture/secret-initial" "$fixture/secret-$phase"
  if [[ $SCENARIO == upgrade ]]; then
    test "$(host docker exec "$web" cat /var/app/storage/ci-marker)" = preserved
    test "$(sql 'SELECT count(*) FROM users')" = 1
  elif [[ $phase == initial ]]; then
    test "$(sql 'SELECT count(*) FROM users')" = 0
  fi
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/dawarich/client.py "$domain" "$phase" "$fixture"
  if [[ $phase == initial ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified $SCENARIO on $arch"
