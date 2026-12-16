#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Tracearr check failed at lines %s and %s\n" "$LINENO" "${BASH_LINENO[*]}" >&2' ERR
umask 077
app=denny-tracearr
container=${app}_web_1
fixture="$RUNNER_TEMP/tracearr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec tracearr-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec tracearr-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])30293([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-tracearr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Tracearr'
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
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 30293' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n tracearr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..90}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  return 1
}
web() { host docker exec "$container" "$@"; }

ready
[[ $(web uname -m) == "$(uname -m)" ]]
for service in timescale redis web; do
  host docker inspect "${app}_${service}_1" | jq -e '.[0] |
    .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings | length == 0) and .HostConfig.CapDrop == ["ALL"] and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
done
host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
web node -e '
  const keys = ["JWT_SECRET","COOKIE_SECRET","ENCRYPTION_KEY","BETTER_AUTH_SECRET"].map(k=>process.env[k])
  for (const k of ["DATABASE_URL","REDIS_URL"]) keys.push(new URL(process.env[k]).password)
  if (new Set(keys).size !== 6 || !keys.every(k=>/^[0-9a-f]{64}$/.test(k))) process.exit(1)'
web sh -ec 'test -w /data/backup && test -w /data/tracearr/image-cache'
[[ $(web printenv TZ) == Etc/UTC ]]

# A real, disposable media server on a private bridge. No host port or external account.
host docker run -d --name test-jellyfin --network "${app}_tracearr" \
  -e PUID=1000 -e PGID=1000 \
  linuxserver/jellyfin:version-12.4ubu2604@sha256:3894d9eae88418d3cf9ac6349392d2c4dad818365a59565d19edc38098897044
key=$(docker exec -i tracearr-host docker exec -i "$container" node --input-type=module < .github/tests/tracearr/jellyfin.mjs)
[[ -n $key ]]
app_password="Aa9!$(openssl rand -hex 18)"
for phase in install restart; do
  echo "Testing Tracearr over the Umbrel HTTPS route after $phase"
  printf '%s\n%s\n%s\n' "$password" "$app_password" "$key" | python3 -u .github/tests/tracearr/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    host docker network disconnect "${app}_tracearr" test-jellyfin
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
    for attempt in {1..100}; do
      if [[ $(web printenv TZ 2>/dev/null) == Europe/Berlin ]]; then break; fi
      sleep 2
    done
    ready
    [[ $(web printenv TZ) == Europe/Berlin ]]
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ready
    host docker network connect "${app}_tracearr" test-jellyfin
  fi
done
echo "Verified Tracearr on $(uname -m)"
