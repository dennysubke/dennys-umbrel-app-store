#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "AppFlowy check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-appflowy
fixture="$RUNNER_TEMP/appflowy"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec appflowy-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec appflowy-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18517([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-appflowy/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install AppFlowy'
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
       timeout 12 docker exec appflowy-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18517' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n appflowy-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .credentials.defaultUsername == "admin@example.com") | .credentials.defaultPassword | select(length >= 12)')
member="Test1!$(openssl rand -hex 15)"
for value in "$password" "$admin" "$member"; do echo "::add-mask::$value"; done

ready() {
  local name state
  for name in postgres redis minio gotrue cloud web admin worker search gateway; do
    state=$(host docker inspect -f '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{end}}' "${app}_${name}_1" 2>/dev/null) || return 1
    [[ "$state" == "running healthy" || "$state" == "running " ]] || return 1
  done
  [[ "$(host docker exec "${app}_gotrue_1" printenv GOTRUE_DISABLE_SIGNUP)" == "$1" ]] || return 1
}
for phase in install settings restart; do
  signup_closed=true
  if [[ $phase == install ]]; then signup_closed=false; fi
  for attempt in {1..100}; do
    if ready "$signup_closed"; then break; fi
    sleep 3
  done
  ready "$signup_closed"
  echo "Healthy AppFlowy services on $arch after $phase"
  if [[ $phase == install ]]; then
    for name in postgres redis minio gotrue cloud web admin worker search gateway; do
      container="${app}_${name}_1"
      host docker inspect "$container" | jq -e '.[0] |
        (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
        (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
        all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
      image=$(host docker inspect -f '{{.Image}}' "$container")
      test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    done
    test "$(host docker exec "${app}_web_1" printenv APPFLOWY_BASE_URL)" = "https://$domain:18517"
    test "$(host docker exec "${app}_web_1" printenv APPFLOWY_WS_BASE_URL)" = "wss://$domain:18517/ws/v2"
    host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  fi
  printf '%s\n%s\n%s\n' "$password" "$admin" "$member" | python3 -u .github/tests/appflowy/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"GOTRUE_DISABLE_SIGNUP","value":"true"}]' >/dev/null
  elif [[ $phase == settings ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "AppFlowy verified on $arch"
