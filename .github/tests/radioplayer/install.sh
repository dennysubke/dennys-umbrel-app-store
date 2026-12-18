#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "RadioPlayer check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-radioplayer
container=${app}_web_1
fixture="$RUNNER_TEMP/radioplayer"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec radioplayer-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec radioplayer-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18497([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-radioplayer/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install RadioPlayer'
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
jq -e '.requiresHttps and .port == 18497' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n radioplayer-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
wait_for_site() {
  local attempts=$1
  for ((n=0; n<attempts; n++)); do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 3
  done
  return 1
}
wait_for_site 40
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
# Docker can report tmpfs mounts separately from regular mounts.
host docker inspect "$container" | jq '.[0] | {
  user: .Config.User, networks: (.NetworkSettings.Networks | keys),
  security: (.HostConfig | {ReadonlyRootfs, Privileged, CapDrop, SecurityOpt, PortBindings}),
  mounts: [.Mounts[] | {Type, Destination, RW}],
  tmpfs: (.HostConfig.Tmpfs // {} | keys)
}' > "$fixture/config.json"
cat "$fixture/config.json"
jq -e '
  .user == "101:101" and .security.ReadonlyRootfs and
  (.security.Privileged | not) and (.security.PortBindings | length == 0) and
  (.security.CapDrop | map(ascii_upcase | sub("^CAP_"; ""))) == ["ALL"] and
  any(.security.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  .networks == ["denny-radioplayer_radio"] and
  ([.mounts[] | select(.RW and .Type != "tmpfs") | .Destination] == []) and
  ((.tmpfs + [.mounts[] | select(.Type == "tmpfs") | .Destination]) | unique) == ["/tmp"] and
  all(.mounts[]; .Destination != "/var/run/docker.sock")
' "$fixture/config.json" >/dev/null

web nginx -t -c /opt/nginx.conf
web sh -ec 'test -s /tmp/site/settings.js && test -s /tmp/site/source.tar.gz'
printf '%s\n' "$password" | python3 -u .github/tests/radioplayer/browser.py "$domain" demo
umbrel apps.setSettings.mutate --appId "$app" --environment \
  '[{"name":"RADIO_NAME","value":"Küste & Jazz"},{"name":"URL_STREAMING","value":"https://radio.example.org/live.mp3"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_for_site 40
printf '%s\n' "$password" | python3 -u .github/tests/radioplayer/browser.py "$domain" custom
echo "Verified RadioPlayer and custom station after restart on $arch"
