#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "bitwarden check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-bitwarden
fixture="$RUNNER_TEMP/bitwarden"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec bitwarden-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec bitwarden-host umbreld client "$@"; }

if git grep -nE '(^|[^0-9])(18943)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-bitwarden/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install bitwarden'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec bitwarden-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18943' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n bitwarden-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
container=${app}_server_1
inside() { host docker exec "$container" "$@"; }
wait_for_health() {
  for attempt in {1..125}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 3
  done
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-bitwarden_vault"]) and
    .Config.User == "1000:1000" and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    any(.HostConfig.CapDrop[]; . == "ALL") and
    any(.Mounts[]; .Destination == "/etc/bitwarden" and .RW) and
    any(.Mounts[]; .Destination == "/backups" and .RW) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  local image
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}
master="Aa4!$(openssl rand -hex 21)"
echo "::add-mask::$master"
browse() {
  printf '%s\n%s\n' "$password" "$master" | python3 -u .github/tests/bitwarden/browser.py "$domain" "$1"
}

wait_for_health
inside test -f /tmp/setup-active
browse install
inside test -s /etc/bitwarden/vault.db
test "$(inside stat -c %a /etc/bitwarden/umbrel-installation.json)" = 600
original=$(inside sha256sum /etc/bitwarden/{identity.pfx,identity.pfx.password,umbrel-installation.json})
inside /backup-db.sh
inside sh -ec '
  set -- /backups/bitwarden-lite_*.tar.gz
  test -s "$1" && test "$(stat -c %a "$1")" = 600
  tar -tzf "$1" > /tmp/contents
  grep -q "database/vault_.*\.db" /tmp/contents
  grep -q "config/data-protection/key-.*\.xml" /tmp/contents
  grep -q "config/umbrel-installation.json" /tmp/contents
'
echo 'SQLite archive includes the key ring and private settings'
umbrel apps.setSettings.mutate --appId "$app" --environment \
  '[{"name":"globalSettings__disableUserRegistration","value":"true"}]' >/dev/null
wait_for_health
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
wait_for_health
inside test ! -f /tmp/setup-active
test "$(inside sha256sum /etc/bitwarden/{identity.pfx,identity.pfx.password,umbrel-installation.json})" = "$original"
browse restart
echo "Verified Bitwarden Lite on $arch"
