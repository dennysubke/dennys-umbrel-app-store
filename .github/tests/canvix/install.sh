#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Canvix check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-canvix
container=${app}_web_1
fixture="$RUNNER_TEMP/canvix"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec canvix-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec canvix-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18484([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-canvix/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Canvix'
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
jq -e '.requiresHttps and .port == 18484' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n canvix-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
database=${app}_db_1
app_password=$(openssl rand -hex 18)
for phase in install restart admin; do
  ready=false
  for attempt in {1..100}; do
    if host docker inspect "$container" "$database" 2>/dev/null |
        jq -e --arg phase "$phase" 'length == 2 and all(.[]; .State.Health.Status == "healthy")
          and ($phase != "admin" or any(.[0].Config.Env[]; . == "CANVIX_ADMIN_USERS=studio"))' >/dev/null; then
      ready=true
      break
    fi
    sleep 2
  done
  if [[ $ready != true ]]; then echo "Timed out waiting for $phase" >&2; exit 1; fi

  host docker inspect "$container" "$database" | jq -e '
    all(.[]; (.HostConfig.Privileged | not) and ((.HostConfig.PortBindings // {}) | length == 0)
      and all(.Mounts[]; .Destination != "/var/run/docker.sock"))
    and .[0].Config.User == "1001:1001" and .[0].HostConfig.ReadonlyRootfs
    and .[0].HostConfig.CapDrop == ["ALL"]
    and (.[0].NetworkSettings.Networks | keys == ["denny-canvix_canvix", "denny-canvix_database"])
    and (.[1].NetworkSettings.Networks | keys == ["denny-canvix_database"])
    and any(.[1].Mounts[]; .Destination == "/var/lib/postgresql/data" and .RW)' >/dev/null
  host docker network inspect denny-canvix_database | jq -e '.[0].Internal' >/dev/null
  for service in "$container" "$database"; do
    image=$(host docker inspect -f '{{.Image}}' "$service")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done

  printf '%s\n%s\n' "$password" "$app_password" |
    python3 -u .github/tests/canvix/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  elif [[ $phase == restart ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment \
      '[{"name":"CANVIX_ADMIN_USERS","value":"studio"}]'
  fi
done
echo "Verified Canvix on $arch"
