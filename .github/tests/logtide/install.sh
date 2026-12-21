#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "logtide check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-logtide
fixture="$RUNNER_TEMP/logtide"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec logtide-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec logtide-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18956([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-logtide/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install LogTide'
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
       timeout 12 docker exec logtide-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18956' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n logtide-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
owner_password=$(jq -er 'select(.credentials.username == "umbrel@logtide.local") | .credentials.password | select(length >= 12)' <<<"$details")
echo "::add-mask::$owner_password"

ready() {
  local name=$1 image
  for attempt in {1..80}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$name" | jq -e '.[0] |
    .State.Health.Status == "healthy" and .HostConfig.Privileged == false and
    (.HostConfig.PortBindings // {} | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$name")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}

for stage in install restart; do
  for service in postgres backend worker web gateway; do
    echo "Checking $service ($stage)"
    name="${app}_${service}_1"
    ready "$name"
    if [[ $service != postgres ]]; then
      host docker inspect "$name" | jq -e '.[0] | .Config.User == "1000:1000" and
        .HostConfig.ReadonlyRootfs and .HostConfig.CapDrop == ["ALL"]' >/dev/null
    fi
  done
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  host docker exec "${app}_postgres_1" psql -U logtide -d logtide -Atc \
    "SELECT extversion FROM pg_extension WHERE extname='timescaledb'" | grep -Fx 2.32.3
  host docker exec "${app}_backend_1" sh -ec 'test "$DEFAULT_ORG_RETENTION_DAYS" = 30 && test -w /app/packages/backend/data'
  host docker inspect "${app}_worker_1" | jq -e '.[0].Config.Env | all(.[]; startswith("INITIAL_ADMIN_PASSWORD=") | not)' >/dev/null
  printf '%s\n%s\n' "$password" "$owner_password" | python3 -u .github/tests/logtide/browser.py "$domain" "$stage" "$fixture"
  if [[ $stage == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
rm -f "$fixture/project.json"
echo "Verified LogTide on native $arch"
