#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "portracker check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-portracker
fixture="$RUNNER_TEMP/portracker"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec portracker-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec portracker-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28418([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-portracker/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Portracker'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' portracker-host)
[[ $host_ip =~ ^10\.211\.57\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name portracker-repo --network container:portracker-host \
  --user "$(id -u):$(id -g)" --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$fixture/repositories:/fixture/repositories:ro" -v "$fixture/node_modules:/fixture/node_modules:ro" \
  -v "$fixture/url:/fixture/url" -v "$PWD/.github/tests/putzonaut/umbrel-git-server.cjs:/server.cjs:ro" \
  node:26.13.1-bookworm@sha256:893ea48106e988a5f91e69629d6472600daa9d0494adf7db87eb0b886ce82255 \
  node /server.cjs /fixture
# Only inspect the empty, disposable test host. Never dump a configured host's logs.
boot_errors() {
  host journalctl -u umbrel --no-pager -o cat -n 180 |
    grep -Ei 'error|exception|denied|cannot|failed to|unsupported|not found|refused|already in use|^ *at ' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -32 | cut -c1-220 || true
}
wait_for_umbrel() {
  local deadline=$((SECONDS + $1))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null "http://$host_ip/" 2>/dev/null &&
       timeout 12 docker exec portracker-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel 85; then
  echo 'The empty test host is still unavailable. Checking services before a restart.'
  host systemctl is-active docker umbrel avahi-daemon || true
  host systemctl show umbrel -p NRestarts -p ExecMainStatus || true
  boot_errors
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel 45; then
    host systemctl --failed --no-pager || true
    boot_errors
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
jq -e '.requiresHttps and .port == 28418' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n portracker-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

wait_for_service() {
  local name=$1
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

reader="${app}_reader_1"
web="${app}_web_1"
wait_for_service "$reader"
image=$(host docker inspect -f '{{.Image}}' "$reader")
# A test container with both a loopback-only mapping and an internal port.
host docker run -d --name test-photos --restart unless-stopped --user 1000:1000 \
  --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -e TEST_VARIABLE=not-for-dashboard --label test.label=not-for-dashboard \
  -p 127.0.0.1:23456:23454 --expose 23455 "$image" node -e \
  'require("http").createServer((req,res)=>res.end("ok")).listen(23454)'

for phase in install restart; do
  for container in "$reader" "$web"; do
    wait_for_service "$container"
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      .HostConfig.ReadonlyRootfs and .HostConfig.PidMode != "host" and .HostConfig.CapDrop == ["ALL"] and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges"))' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$reader" | jq -e '.[0] |
    .HostConfig.NetworkMode == "none" and
    any(.Mounts[]; .Destination == "/var/run/docker.sock" and (.RW | not)) and
    ([.Mounts[] | select((.Destination | startswith("/tables/")) and (.RW | not))] | length == 4)' >/dev/null
  host docker inspect "$web" | jq -e '.[0] |
    .Config.User == "1000:1000" and (.NetworkSettings.Networks | keys == ["denny-portracker_dashboard"]) and
    any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/data/portracker"))) and
    any(.Mounts[]; .Destination == "/run/inventory" and (.RW | not)) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock" and (.Destination | startswith("/tables/") | not))' >/dev/null
  host docker exec "$web" sh -ec '
    test ! -e /var/run/docker.sock
    test -s /data/portracker.db
    test -S /run/inventory/ports.sock'
  printf '%s\n' "$password" | python3 -u .github/tests/portracker/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Passed on $arch. Portracker retained its note across an Umbrel restart."
