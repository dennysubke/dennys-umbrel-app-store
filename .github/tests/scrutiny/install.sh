#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Scrutiny check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-scrutiny
container=${app}_web_1
fixture="$RUNNER_TEMP/scrutiny"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec scrutiny-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec scrutiny-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(18485)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-scrutiny/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
# Ship a test executable only to this throwaway local Git fixture. Scrutiny
# uses the real smartctl on startup and only the explicit CI run selects this.
install -m 755 .github/tests/scrutiny/smartctl "$repo/$app/data/collector/test-smartctl"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Scrutiny'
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
jq -e '.requiresHttps and .port == 18485' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n scrutiny-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
collector=${app}_collector_1
db=${app}_influxdb_1
for phase in install restart; do
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]] &&
       [[ $(host docker inspect -f '{{.State.Running}}' "$collector" 2>/dev/null) == true ]]; then
      break
    fi
    sleep 2
  done
  for unit in "$db" "$container" "$collector"; do
    image=$(host docker inspect -f '{{.Image}}' "$unit")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$unit" | jq -e '.[0] | .State.Running and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock" and .Source != "/dev")' >/dev/null
  done
  host docker inspect "$db" | jq -e '.[0] | .State.Health.Status == "healthy" and
    (.NetworkSettings.Networks | keys == ["denny-scrutiny_database"])' >/dev/null
  host docker inspect "$container" | jq -e '.[0] | .State.Health.Status == "healthy" and
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Devices | length == 0) and (.HostConfig.CapAdd | length == 0)' >/dev/null
  host docker inspect "$collector" | jq -e '.[0] | .HostConfig.ReadonlyRootfs and
    (.NetworkSettings.Networks | keys == ["denny-scrutiny_metrics"]) and
    all(.HostConfig.Devices[]?; .CgroupPermissions == "r" and
      (.PathOnHost | test("^/dev/(sd[a-z]{1,2}|nvme[0-9]{1,2})$"))) and
    all(.Mounts[]; .RW == false)' >/dev/null
  host test -s "/home/umbrel/umbrel/app-data/$app/drive-access.yml"
  host docker exec "$collector" smartctl --version | grep -q 'smartctl 7.5'
  if [[ $phase == install ]]; then
    # Feed only this one invocation simulated smartctl output. The real
    # collector handles discovery, registration and upload to the real API.
    host docker exec "$collector" test -x /opt/scrutiny/config/test-smartctl
    host docker exec -e COLLECTOR_COMMANDS_METRICS_SMARTCTL_BIN=/opt/scrutiny/config/test-smartctl \
      "$collector" /opt/scrutiny/bin/scrutiny-collector-metrics run
  fi
  printf '%s\n' "$password" | python3 -u .github/tests/scrutiny/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Scrutiny, SMART ingestion and persistence on $arch"
