#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "temps check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-temps
fixture="$RUNNER_TEMP/temps"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec temps-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec temps-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(1894[89]|18950)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-temps/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install temps'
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
       timeout 12 docker exec temps-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.port == 18948' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n temps-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
export TEMPS_OWNER="$password"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 18948 and .requiresHttps) | .credentials | select(.defaultUsername == "admin@temps.local" and (.defaultPassword | length) >= 36)' > "$fixture/credentials.json"
echo "::add-mask::$(jq -r .defaultPassword "$fixture/credentials.json")"

engine="${app}_engine_1"
server="${app}_server_1"
pg="${app}_postgres_1"
for stage in install restart; do
  if [[ $stage == restart ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
  echo "Checking the three services after $stage"
  for attempt in {1..100}; do
    if host docker inspect "$server" "$engine" "$pg" 2>/dev/null |
      jq -e 'length==3 and all(.[]; .State.Health.Status=="healthy")' >/dev/null; then break; fi
    sleep 3
  done
  host docker inspect "$server" "$engine" "$pg" | jq -e 'length == 3 and
    all(.[]; .State.Health.Status == "healthy" and .HostConfig.NetworkMode != "host" and
      all(.Mounts[]; .Source != "/var/run/docker.sock" and .Source != "/run/docker.sock") and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not)) and
    .[0].Config.User == "1000:1000" and (.[0].HostConfig.Privileged | not) and
    .[0].HostConfig.NetworkMode == ("container:" + .[1].Id) and
    (.[0].HostConfig.PortBindings | length) == 0 and
    .[1].HostConfig.Privileged and (.[1].HostConfig.PortBindings | length) == 2 and
    .[1].HostConfig.PortBindings["3000/tcp"][0].HostPort == "18949" and
    .[1].HostConfig.PortBindings["3443/tcp"][0].HostPort == "18950" and
    (.[2].HostConfig.Privileged | not) and (.[2].HostConfig.PortBindings | length) == 0' >/dev/null
  for component in "$server" "$engine" "$pg"; do
    image=$(host docker inspect -f '{{.Image}}' "$component")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  ip=$(host docker inspect "$engine" | jq -er '.[0].HostConfig.PortBindings["3000/tcp"][0].HostIp')
  [[ "$ip" =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) ]]
  host docker exec "$engine" ip route show | grep -q "^blackhole 169.254.0.0/16"
  host docker exec "$engine" docker info --format 'Nested storage driver {{.Driver}}'
  host docker exec "$server" /usr/local/bin/temps --version
  code=$(curl --noproxy '*' -sS -o /dev/null --max-time 10 -w '%{http_code}' "http://$ip:18949/api/auth/login")
  test "$code" = 404
  timeout 8 bash -c 'exec 3<>/dev/tcp/$1/18950' _ "$ip"
  python3 -u .github/tests/temps/check.py "$domain" "$stage" "$ip"
  host docker exec "$engine" docker ps --format '{{.Image}}' | grep -q nginx
  if host docker ps --format '{{.Image}}' | grep -q nginx; then exit 1; fi
done
echo "Verified Temps on $arch"
