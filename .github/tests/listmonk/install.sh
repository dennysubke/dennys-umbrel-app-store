#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "listmonk check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-listmonk
fixture="$RUNNER_TEMP/listmonk"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec listmonk-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec listmonk-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18521([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-listmonk/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install listmonk'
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
       timeout 12 docker exec listmonk-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18521 and .credentials.username == "admin"' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n listmonk-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(jq -er '.credentials.password | select(length >= 8)' <<<"$details")
echo "::add-mask::$admin"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

for phase in install restart; do
  for attempt in {1..60}; do
    state=$(host docker inspect -f '{{.State.Health.Status}}' "${app}_web_1" 2>/dev/null || true)
    [[ $state == healthy ]] && break
    sleep 2
  done
  [[ $state == healthy ]]
  echo "Checking native $arch services after $phase"
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  for job in setup defaults; do
    host docker inspect "${app}_${job}_1" | jq -e '.[0].State | .Status == "exited" and .ExitCode == 0' >/dev/null
  done
  for service in db web; do
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] | .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "${app}_web_1" | jq -e '.[0] | .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and all(.Config.Env[]; startswith("LISTMONK_ADMIN_") | not) and
    any(.Mounts[]; .Destination=="/listmonk/uploads" and .RW and (.Source | endswith("/data/uploads")))' >/dev/null
  test "$(host docker exec "${app}_db_1" psql -U postgres -d listmonk -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='listmonk'")" = f
  if [[ $phase == restart ]]; then
    host docker run -d --name listmonk-mail --network "${app}_frontend" \
      axllent/mailpit@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d >/dev/null
  fi
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/listmonk/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
for attempt in {1..15}; do
  if host docker exec "${app}_web_1" wget -qO- http://listmonk-mail:8025/api/v1/messages |
      jq -e 'any(.messages[]; .To[0].Address == "reader@example.org")' >/dev/null; then
    echo "Verified SMTP delivery to a disposable local mailbox on $arch"
    exit 0
  fi
  sleep 2
done
echo 'The local mailbox did not receive the test email' >&2
exit 1
