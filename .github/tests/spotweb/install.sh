#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "spotweb check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-spotweb
fixture="$RUNNER_TEMP/spotweb"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec spotweb-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec spotweb-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18955([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-spotweb/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Spotweb'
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
       timeout 12 docker exec spotweb-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18955' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n spotweb-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
owner_password=$(jq -er 'select(.credentials.username == "umbrel") | .credentials.password | select(length >= 12)' <<<"$details")
echo "::add-mask::$owner_password"

ready() {
  local name=$1 image
  for attempt in {1..80}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$name" | jq -e '.[0] |
    .State.Health.Status == "healthy" and .HostConfig.Privileged == false and
    (.HostConfig.PortBindings // {} | length == 0) and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$name")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}

start_news() {
  local name=$1
  docker exec -i spotweb-host docker exec -i "$name" sh -c 'cat > /tmp/news.php' < .github/tests/spotweb/news.php
  host docker exec -d "$name" php /tmp/news.php
  for attempt in {1..15}; do
    if host docker exec "$name" test -f /tmp/news-ready; then return 0; fi
    sleep 1
  done
  return 1
}

web="${app}_web_1"
retriever="${app}_retriever_1"
for stage in install restart; do
  for service in db web retriever; do
    ready "${app}_${service}_1"
  done
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  host docker inspect "$web" "$retriever" | jq -e 'all(.[];
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    any(.Mounts[]; .Destination == "/var/www/spotweb/cache" and .RW))' >/dev/null
  if [[ $stage == install ]]; then
    start_news "$web"
    start_news "$retriever"
    host docker exec "$web" sh -c 'echo cached > /var/www/spotweb/cache/ci-test'
  fi
  printf '%s\n%s\n' "$password" "$owner_password" | python3 -u .github/tests/spotweb/browser.py "$domain" "$stage"
  if [[ $stage == install ]]; then
    host docker exec "$web" grep -Fxq free.pt /tmp/groups
    for attempt in {1..35}; do
      if host docker exec "$retriever" grep -Fxq free.pt /tmp/groups 2>/dev/null; then break; fi
      sleep 2
    done
    host docker exec "$retriever" grep -Fxq free.pt /tmp/groups
    echo "Manual connection test and scheduled retrieval reached the local news servers"
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  else
    host docker exec "$web" grep -Fxq cached /var/www/spotweb/cache/ci-test
  fi
done
echo "Verified Spotweb on native $arch"
