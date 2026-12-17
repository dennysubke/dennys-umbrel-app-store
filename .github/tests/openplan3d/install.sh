#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenPlan3D check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openplan3d
container=${app}_web_1
fixture="$RUNNER_TEMP/openplan3d"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openplan3d-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec openplan3d-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13030([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-openplan3d/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenPlan3D'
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
jq -e '.requiresHttps and .port == 13030' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n openplan3d-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
wait_for_build() {
  local attempts=$1
  for ((n=0; n<attempts; n++)); do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 3
  done
  return 1
}
wait_for_build 350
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
  .user == "1000:1000" and .security.ReadonlyRootfs and
  (.security.Privileged | not) and (.security.PortBindings | length == 0) and
  (.security.CapDrop | map(ascii_upcase | sub("^CAP_"; ""))) == ["ALL"] and
  any(.security.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  .networks == ["denny-openplan3d_openplan3d"] and
  ([.mounts[] | select(.RW and .Type != "tmpfs") | .Destination] == ["/data"]) and
  ((.tmpfs + [.mounts[] | select(.Type == "tmpfs") | .Destination]) | unique) == ["/tmp"] and
  all(.mounts[]; .Destination != "/var/run/docker.sock")
' "$fixture/config.json" >/dev/null

web sh -ec 'test -s /data/site-*/build/index.js && test ! -e /data/building'
stamp=$(web sh -c 'stat -c "%i:%Y" /data/site-*/build/adapter-node.js')
printf '%s\n' "$password" | python3 -u .github/tests/openplan3d/browser.py "$domain"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_for_build 30
test "$(web sh -c 'stat -c "%i:%Y" /data/site-*/build/adapter-node.js')" = "$stamp"
web node -e "fetch('http://127.0.0.1:3000/editor').then(r=>process.exit(r.ok?0:1))"
echo "Verified OpenPlan3D on $arch"
