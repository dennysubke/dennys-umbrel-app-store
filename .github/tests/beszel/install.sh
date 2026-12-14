#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Beszel check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-beszel
container=${app}_hub_1
fixture="$RUNNER_TEMP/beszel"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec beszel-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec beszel-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18090([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-beszel/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Beszel'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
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
jq -e '.requiresHttps and .port == 18090 and .credentials.username == "admin@umbrel.local"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n beszel-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "${app}_hub_1" "${app}_metrics_1" "${app}_agent_1" 2>/dev/null |
      jq -e 'length == 3 and all(.[]; .State.Health.Status == "healthy")' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

check_ui() {
  jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json" |
    python3 .github/tests/beszel/browser.py "$domain" "$1"
}

ready
for service in hub agent metrics pair; do
  name="${app}_${service}_1"
  host docker inspect "$name" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0)' >/dev/null
  image=$(host docker inspect "$name" --format '{{.Image}}')
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64) arch=arm64 ;;
    *) exit 1 ;;
  esac
  [[ $(host docker image inspect "$image" --format '{{.Architecture}}') == "$arch" ]]
  if [[ $service != metrics ]]; then
    host docker inspect "$name" | jq -e 'all(.[0].Mounts[]; .Source != "/var/run/docker.sock" and .Source != "/run/docker.sock")' >/dev/null
  fi
done
host docker inspect "${app}_metrics_1" | jq -e '.[0] |
  .HostConfig.NetworkMode == "none" and .HostConfig.ReadonlyRootfs and
  any(.Mounts[]; .Destination == "/var/run/docker.sock" and (.RW | not))' >/dev/null
host docker inspect "${app}_agent_1" | jq -e '.[0] |
  .HostConfig.NetworkMode == "host" and any(.Mounts[]; .Destination == "/metrics" and (.RW | not))' >/dev/null
host docker inspect "$container" | jq -e '.[0] |
  (.NetworkSettings.Networks | keys == ["denny-beszel_frontend"]) and
  any(.Mounts[]; .Destination == "/beszel_data" and .RW)' >/dev/null
host docker exec -i "${app}_metrics_1" python -IB - < .github/tests/beszel/metrics.py
check_ui install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_ui restart
echo "Verified Beszel on $(uname -m)"
