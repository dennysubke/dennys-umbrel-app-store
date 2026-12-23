#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "opnform check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-opnform
fixture="$RUNNER_TEMP/opnform"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec opnform-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec opnform-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28417([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-opnform/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpnForm'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' opnform-host)
[[ $host_ip =~ ^10\.211\.57\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name opnform-repo --network container:opnform-host \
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
       timeout 12 docker exec opnform-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28417' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n opnform-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

account="Aa9!$(openssl rand -hex 13)"
echo "::add-mask::$account"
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

for phase in install restart; do
  for service in web api client worker scheduler postgres redis; do
    container="${app}_${service}_1"
    wait_for_service "$container"
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    if [[ $service == api || $service == worker || $service == scheduler ]]; then
      # Check the effective host mount after Umbrel rewrites legacy storage paths.
      host docker inspect "$container" | jq -e '.[0].Mounts | any(.[];
        .Destination == "/usr/share/nginx/html/storage" and (.Source | endswith("/data/files")) and .RW)' >/dev/null
    fi
    if [[ $service == redis || $service == postgres ]]; then
      host docker inspect "$container" | jq -e --arg net "${app}_backend" \
        '.[0].NetworkSettings.Networks | keys == [$net]' >/dev/null
    fi
    if [[ $service != postgres ]]; then
      host docker inspect "$container" | jq -e '.[0] |
        .HostConfig.ReadonlyRootfs and (.Config.User | startswith("0:") | not)' >/dev/null
    fi
  done
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  host docker exec "${app}_api_1" sh -ec '
    test -w storage/app
    test -s storage/oauth-private.key && test -s storage/oauth-public.key
    test "$(stat -c %a storage/oauth-private.key)" = 600
    test "$OPNFORM_TELEMETRY_DISABLED" = true && test "$IP_LOCATION_PROVIDER" = none
    test "$MAIL_MAILER" = array && test -n "$APP_KEY" && test -n "$JWT_SECRET"
    test "$FRONT_API_SECRET" != "$JWT_SECRET" && test "$DB_PASSWORD" != "$JWT_SECRET"
  '
  fingerprint=$(host docker exec "${app}_api_1" sha256sum storage/oauth-public.key)
  if [[ $phase == install ]]; then
    saved_fingerprint=$fingerprint
  else
    test "$saved_fingerprint" = "$fingerprint"
  fi
  printf '%s\n%s\n' "$password" "$account" | \
    xvfb-run -a python3 -u .github/tests/opnform/browser.py "$domain" "$phase"
  echo "Verified $phase on native $arch"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
