#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Immich Minigames check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-immich-minigames
fixture="$RUNNER_TEMP/immich-minigames"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec immich-minigames-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec immich-minigames-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(22831)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-immich-minigames/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Immich Minigames'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null

# The Umbrel CLI exits immediately after writing JSON. Writing to a regular
# file inside the host avoids truncated registry output on a Docker pipe.
registry_ready() {
  host sh -ec 'umbreld client appStore.registry.query > /tmp/immich-minigames-registry.json && cat /tmp/immich-minigames-registry.json' |
    jq -e '[.[].apps[].id] | contains(["immich", "denny-immich-minigames"])' >/dev/null
}
for attempt in {1..80}; do
  if registry_ready; then break; fi
  sleep 2
done
registry_ready
install_app() {
  local target=$1 status
  # Umbrel rolls back a failed image pull. Retry only transient registry
  # failures, never a migration, startup failure or timed-out CLI operation.
  for attempt in 1 2 3; do
    echo "Installing $target on $(uname -m), attempt $attempt"
    if umbrel apps.install.mutate --appId "$target" >"$fixture/install.log" 2>&1; then
      break
    else
      status=$?
    fi
    tail -60 "$fixture/install.log" >&2
    if [[ $status != 1 || $attempt == 3 ]] ||
       ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
      exit "$status"
    fi
    echo 'Registry download interrupted. Retrying after a short delay.'
    sleep "$((attempt * 15))"
  done
  echo "Umbrel installed $target"
}

install_app immich
for attempt in {1..120}; do
  if host docker exec immich_server_1 node -e "fetch('http://127.0.0.1:2283/api/server/ping').then(r=>process.exit(r.ok?0:1))" 2>/dev/null; then break; fi
  sleep 2
done
# Synthetic data in the freshly installed instance. Only the test container sees the owner session.
docker exec -i immich-minigames-host docker exec -i immich_server_1 node - < .github/tests/immich-minigames/library.cjs > "$fixture/key"
test -s "$fixture/key"
install_app "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.port == 22831' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n immich-minigames-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
for phase in setup play restart; do
  for part in db backend web; do
    name="${app}_${part}_1"
    for attempt in {1..90}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] | .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  { echo "$password"; jq -er '.credentials.password | select(length >= 12)' "$fixture/details.json"; } |
    python3 -u .github/tests/immich-minigames/browser.py "$domain" "$phase" "$fixture"

  if [[ $phase == setup ]]; then
    config=$(jq -n --rawfile value "$fixture/key" '[{name:"IMMICH_API_KEY", value:($value | rtrimstr("\n"))}]')
    umbrel apps.setSettings.mutate --appId "$app" --environment "$config" >/dev/null
    for attempt in {1..90}; do
      if host docker exec "${app}_backend_1" sh -ec 'test -n "$IMMICH_API_KEY"' 2>/dev/null; then break; fi
      sleep 2
    done
    host docker exec "${app}_backend_1" sh -ec 'test -n "$IMMICH_API_KEY"'
  elif [[ $phase == play ]]; then
    host docker exec "${app}_db_1" psql -U player -d games -Atc "select count(*) from asset" | grep -qx 16
    host docker exec "${app}_db_1" psql -U player -d games -Atc "select not has_schema_privilege('source','usage') and not has_table_privilege('asset','update')" | grep -qx t
    host docker exec immich_postgres_1 psql -U immich -d immich -Atc "select count(*) from pg_roles where rolname='player'" | grep -qx 0
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified both logins, real previews, game history and database isolation on $arch"
