#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Messer Swipe check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-messer-swipe
container=${app}_web_1
fixture="$RUNNER_TEMP/messer-swipe"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec messer-swipe-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec messer-swipe-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])14321([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-messer-swipe/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Messer Swipe'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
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
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 14321' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n messer-swipe-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
ready() {
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  return 1
}
ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  .HostConfig.CapDrop == ["ALL"] and (.NetworkSettings.Networks | keys == ["denny-messer-swipe_swipe"]) and
  any(.Mounts[]; .Destination == "/app/data" and .RW) and
  all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
test "$(web printenv APP_PUBLIC_URL)" = "https://$domain:14321"
web sh -ec 'test "${#AUTH_SECRET}" -ge 32 && test -w /app/data && test -s /app/data/swiparr.db'
test "$(web printenv ALLOW_PRIVATE_PROVIDER_URLS)" = true

# Put a real Jellyfin server only on the app's test network.
host docker run -d --name test-jellyfin --network "${app}_swipe" \
  -e PUID=1000 -e PGID=1000 \
  linuxserver/jellyfin:version-12.4ubu2604@sha256:3894d9eae88418d3cf9ac6349392d2c4dad818365a59565d19edc38098897044
media_password=$(docker exec -i messer-swipe-host docker exec -i "$container" node --input-type=module < .github/tests/messer-swipe/jellyfin.mjs)
test -n "$media_password"
for phase in install restart; do
  ready
  printf '%s\n%s\n' "$password" "$media_password" | python3 -u .github/tests/messer-swipe/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    host docker rm -f test-jellyfin
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"TMDB_DEFAULT_REGION","value":"GB"}]' >/dev/null
    for attempt in {1..100}; do
      if [[ $(web printenv TMDB_DEFAULT_REGION 2>/dev/null) == GB ]]; then break; fi
      sleep 2
    done
    test "$(web printenv TMDB_DEFAULT_REGION)" = GB
    ready
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Messer Swipe on $arch"
