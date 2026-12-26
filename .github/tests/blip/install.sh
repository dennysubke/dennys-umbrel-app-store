#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "blip check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-blip
fixture="$RUNNER_TEMP/blip"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec blip-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec blip-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])18648([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-blip/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install blip'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' blip-host)
[[ $host_ip =~ ^10\.211\.75\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name blip-repo --network container:blip-host \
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
       timeout 12 docker exec blip-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18648' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n blip-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

service="${app}_web_1"
for phase in install restart; do
  wait_for_service "$service"
  image=$(host docker inspect -f '{{.Image}}' "$service")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$service" | jq -e '.[0] |
    .Config.User == "1000:1000" and .State.Running and (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    .HostConfig.ReadonlyRootfs and (.HostConfig.CapDrop | index("ALL") != null) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-blip_frontend"]) and
    any(.Mounts[]; .Destination == "/opt/blip" and (.RW | not)) and
    ([.Mounts[] | select(.RW and .Type == "bind") | .Destination] | sort) == ["/cache", "/history"]' >/dev/null
  host docker exec "$service" sh -exc '
    test "$(id -u):$(id -g)" = 1000:1000
    test "$(/cache/blip --version)" = "blip 0.11.1"
    test -s /history/tests.sqlite
    # Test the mount itself. BusyBox test -w can use owner mode bits on a read-only bind.
    if touch /opt/blip/.ci-write-probe 2>/dev/null; then
      echo "Web assets must be read-only" >&2
      exit 1
    fi
    test ! -e /var/run/docker.sock
  '
  cache=$(host docker exec "$service" stat -c '%i %Y' /cache/blip)
  if [[ $phase == install ]]; then
    initial=$cache
    docker exec -i blip-host docker exec -i "$service" python -IBu - /opt/blip /cache/blip /history/tests.sqlite \
      < .github/tests/blip/loopback.py
    # Small, bounded public connectivity check. The local fixture remains reproducible
    # even when an external provider blocks a hosted CI network.
    host docker exec "$service" /cache/blip --cli --no-update-check --no-save --privacy --json \
      --duration 2 --max-bytes 10 --streams 1 > "$fixture/external.json" || true
    if jq -e '.ok and .download_mbps > 0 and .upload_mbps > 0' "$fixture/external.json" >/dev/null && test -s "$fixture/external.json"; then
      echo "External speed test completed on $arch"
    else
      echo "::warning::External speed test unavailable from this runner"
    fi
  else
    test "$cache" = "$initial"
  fi
  printf '%s\n' "$password" | python3 -u .github/tests/blip/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Blip on native $arch"
