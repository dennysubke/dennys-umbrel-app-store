#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "giftmanager check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-giftmanager
fixture="$RUNNER_TEMP/giftmanager"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec giftmanager-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec giftmanager-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28406([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-giftmanager/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install GiftManager'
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
       timeout 12 docker exec giftmanager-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28406' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n giftmanager-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

container="${app}_web_1"
web() { host docker exec "$container" "$@"; }
wait_for_web() {
  for attempt in {1..90}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  echo 'GiftManager did not become healthy' >&2
  return 1
}

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
admin=$(openssl rand -hex 18)
member=$(openssl rand -hex 18)
echo "::add-mask::$admin"
echo "::add-mask::$member"

for phase in install restart; do
  wait_for_web
  host docker inspect "$container" | jq -e '.[0] |
    .State.Running and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-giftmanager_giftmanager"]) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/app/data" and .RW)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  web sh -ec '
    test "${#SECRET_KEY}" -ge 32
    test -w /app/data
    test -s /app/data/settings.json
    test -s /app/data/users.json
    test -s /app/data/ideas.json
    test -d /app/data/avatars
  '
  printf '%s\n' "$password" "$admin" "$member" | python3 -u .github/tests/giftmanager/browser.py "$domain" "$phase"
  if host docker logs "$container" 2>&1 | grep -E 'Traceback|Worker failed to boot|WORKER TIMEOUT|Permission denied' >/dev/null; then
    echo 'GiftManager logged an application error' >&2
    exit 1
  fi
  if [[ $phase == install ]]; then
    # Exercise optional TLS mail configuration without connecting to a provider.
    # After the first admin exists, family members can use their own app logins.
    umbrel apps.setSettings.mutate --appId "$app" --appProxyAuthEnabled false \
      --environment '[{"name":"SMTP_SECURITY","value":"ssl"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
    wait_for_web
    web sh -ec 'test "$SMTP_SECURITY" = ssl'
  fi
done
echo "Verified GiftManager on native $arch"
