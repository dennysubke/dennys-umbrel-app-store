#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "lancommander check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-lancommander
fixture="$RUNNER_TEMP/lancommander"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec lancommander-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec lancommander-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28400([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-lancommander/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install LANCommander'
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
       timeout 12 docker exec lancommander-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28400' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n lancommander-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(openssl rand -hex 18)A9
echo "::add-mask::$admin"

check_app() {
  local name service image
  for service in server web; do
    name="${app}_${service}_1"
    for attempt in {1..75}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] |
      .State.Health.Status == "healthy" and .Config.User == "1000:1000" and
      (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
      .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.HostConfig.PortBindings | length == 0) and
      (.NetworkSettings.Networks | keys == ["denny-lancommander_games"]) and
      all(.Mounts[]; .Type != "bind" or (.RW | not) or
        (.Destination == "/app/Data" and (.Source | endswith("/data/server"))))' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  printf '%s\n%s\n' "$password" "$admin" | python3 -u .github/tests/lancommander/browser.py "$domain" "$1"
  host docker exec "${app}_server_1" sh -ec '
    cd /app/Data
    test -s LANCommander.db && test -s Settings.yml
    test -d Uploads && test -d Media && test -d Saves
    test "$(stat -c %u:%a Settings.yml)" = 1000:600
    grep -Eq "AllowRegistration: (false|False)" Settings.yml
  '
}
check_app install
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
echo "LANCommander passed on $arch. Settings, the account and uploaded content survived the restart."
