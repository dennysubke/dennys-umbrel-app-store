#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "HAD check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-had
container=${app}_web_1
fixture="$RUNNER_TEMP/had"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec had-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec had-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])(13037|18556)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-had/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install HAD'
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
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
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
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13037' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n had-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"


ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if [[ $(host docker inspect "$container" -f '{{.RestartCount}}') -ge 3 ]]; then return 1; fi
    sleep 3
  done
  return 1
}

# Use the same Home Assistant version and host networking as Umbrel. Limit
# the temporary onboarding server to loopback and Docker's host gateway.
bridge=$(host docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}')
[[ $bridge =~ ^[0-9.]+$ ]]
host docker run -d --name ha-fixture --network host --tmpfs /config \
  --entrypoint /bin/sh \
  homeassistant/home-assistant:2026.12.2@sha256:03c0f60f78b6957be16883a996aca11ba3b8bb9cdde4110e6f926a85cdcb2c6d \
  -ec "mkdir /config/www
       printf fixture > /config/www/room.png
       printf private > /config/www/index.html
       printf '%s\n' 'http:' '  server_host: [127.0.0.1, $bridge]' 'frontend:' 'person:' 'input_boolean:' '  desk_lamp:' > /config/configuration.yaml
       exec python3 -m homeassistant --config /config --skip-pip" >/dev/null
for attempt in {1..100}; do
  if curl -fsS --noproxy '*' -m 5 http://127.0.0.1:8123/api/onboarding -o /dev/null 2>/dev/null; then break; fi
  sleep 2
done
curl -fsS --noproxy '*' -m 5 http://127.0.0.1:8123/api/onboarding | jq -e 'any(.[]; .step == "user")' >/dev/null
echo 'Disposable Home Assistant is ready'

for phase in install restart; do
  for service in go2rtc web gateway; do
    container="${app}_${service}_1"
    ready
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
      .Config.User == "1000:1000" and (.HostConfig.CapDrop | index("ALL") != null) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    if [[ $service == go2rtc ]]; then
      host docker inspect "$container" | jq -e '.[0].HostConfig.PortBindings |
        keys == ["18556/tcp","18556/udp"]' >/dev/null
    else
      host docker inspect "$container" | jq -e '(.[0].HostConfig.PortBindings // {} | length) == 0' >/dev/null
    fi
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
  done
  container=${app}_web_1
  web test -f /app/data/energy/energy_history.sqlite
  if [[ $phase == install ]]; then
    # An isolated RTSP test card on loopback inside the relay container.
    # No extra published ports or access to a physical camera.
    relay=${app}_go2rtc_1
    host docker exec -d "$relay" go2rtc -config \
      '{"app":{"modules":["rtsp"]},"rtsp":{"listen":"127.0.0.1:18554"},"streams":{"test":null}}'
    sleep 1
    host docker exec -d "$relay" ffmpeg -nostdin -re -f lavfi -i testsrc2=size=320x180:rate=10 \
      -c:v libx264 -preset ultrafast -tune zerolatency -g 10 -bf 0 \
      -f rtsp -rtsp_transport tcp rtsp://127.0.0.1:18554/test
  fi
  printf '%s' "$password" | python3 -u .github/tests/had/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    web test -s /app/data/config/dashboard-config.json
    # Change from the automatic local target to a manually supplied origin.
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment "[{\"name\":\"HASS_URL\",\"value\":\"http://$bridge:8123\"}]" >/dev/null
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    [[ $(web printenv HASS_URL) == "http://$bridge:8123" ]]
  fi
done
echo "Verified HAD on $(uname -m)"
