#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Bambuddy check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-bambuddy
container=${app}_web_1
fixture="$RUNNER_TEMP/bambuddy"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec bambuddy-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec bambuddy-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])7913([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-bambuddy/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Bambuddy'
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
jq -e '.requiresHttps and .port == 7913' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n bambuddy-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
ready() {
  local tz=$1
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg tz "$tz" '.[0] |
         .State.Health.Status == "healthy" and any(.Config.Env[]; . == ("TZ=" + $tz))' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  return 1
}
for phase in install settings restart; do
  if [[ $phase == install ]]; then ready Etc/UTC; else ready Europe/Berlin; fi
  # Docker reports the same capability with or without the CAP_ prefix.
  host docker inspect "$container" | jq '.[0] | {
    Config: {User: .Config.User},
    HostConfig: (.HostConfig | {ReadonlyRootfs, Privileged, CapDrop, CapAdd, PortBindings, SecurityOpt}),
    networks: (.NetworkSettings.Networks | keys),
    Mounts: [.Mounts[] | {Destination, RW}]
  }' > "$fixture/inspect.json"
  cat "$fixture/inspect.json"
  jq -e 'def caps: map(ascii_upcase | sub("^CAP_"; "")) | sort;
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    (.HostConfig.CapDrop | caps) == ["ALL"] and (.HostConfig.CapAdd | caps) == ["NET_BIND_SERVICE"] and
    any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
    (.networks == ["denny-bambuddy_printers"]) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    ([.Mounts[] | select(.RW) | .Destination] | sort) == ["/app/data","/app/logs","/tmp"]' "$fixture/inspect.json" >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  web sh -ec 'test -s /app/data/bambuddy.db && test -w /app/logs && test -w /tmp'
  if [[ $phase == install ]]; then
    web test ! -e /models
    keys=$(web sha256sum /app/data/.jwt_secret /app/data/.mfa_encryption_key)
  else
    [[ $(web sha256sum /app/data/.jwt_secret /app/data/.mfa_encryption_key) == "$keys" ]]
    host docker inspect "$container" | jq -e 'any(.[0].Mounts[]; .Destination == "/models" and .RW == false)' >/dev/null
    web sh -ec 'test -d /models && test -r /models && test ! -w /models'
  fi
  printf '%s\n' "$password" | python3 -u .github/tests/bambuddy/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel files.createDirectory.mutate --path /Home/Models >/dev/null
    umbrel apps.setSettings.mutate --appId "$app" \
      --folderAccess '[{"id":"models","sourcePath":"/Home/Models"}]' \
      --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
  elif [[ $phase == settings ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
if host docker logs "$container" 2>&1 | grep -E 'Application startup failed|Traceback \(most recent call last\)|Read-only file system|Permission denied' >/dev/null; then
  echo 'Bambuddy reported a startup, permissions or runtime error' >&2
  exit 1
fi
echo "Verified Bambuddy on $arch"
