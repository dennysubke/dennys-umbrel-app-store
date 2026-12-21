#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "lychee check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-lychee
fixture="$RUNNER_TEMP/lychee"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec lychee-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec lychee-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18959([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-lychee/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Lychee'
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
       timeout 12 docker exec lychee-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18959' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n lychee-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(openssl rand -hex 18)
echo "::add-mask::$admin"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

web="${app}_web_1"
worker="${app}_worker_1"
db="${app}_db_1"
source_dir=/home/umbrel/umbrel/home/Lychee-import

photo_count() {
  host docker exec "$db" sh -ec 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -ulychee -N -B lychee -e "SELECT COUNT(*) FROM photos"'
}

for phase in install import restart; do
  for unit in "$db" "$web" "$worker"; do
    for attempt in {1..100}; do
      state=$(host docker inspect -f '{{.State.Health.Status}}' "$unit" 2>/dev/null || true)
      [[ $state == healthy ]] && break
      sleep 3
    done
    [[ $state == healthy ]]
    host docker inspect "$unit" | jq -e '.[0] | .State.Running and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$unit")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  zone=UTC
  if [[ $phase != install ]]; then
    zone=Europe/Berlin
    for unit in "$web" "$worker"; do
      host docker inspect "$unit" | jq -e 'any(.[0].Mounts[]; .Destination == "/import" and .RW == false)' >/dev/null
      host docker exec -u 1000 "$unit" test -r /import/source.png
    done
  fi
  host docker exec -u 1000 "$web" php -r '
    require "vendor/autoload.php";
    $config = require "bootstrap/cache/config.php";
    if ($config["app"]["timezone"] !== $argv[1] ||
        $config["mail"]["default"] !== "array" ||
        $config["cache"]["default"] !== "database" ||
        $config["queue"]["default"] !== "database" ||
        $config["app"]["debug"] ||
        !is_writable("public/dist/user.css") ||
        !is_writable("public/dist/custom.js")) exit(1);
  ' "$zone"
  test "$(host docker exec "$worker" printenv TIMEZONE)" = "$zone"
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/lychee/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    test "$(photo_count)" = 1
    umbrel files.createDirectory.mutate --path /Home/Lychee-import >/dev/null
    host docker cp "$web:/app/public/img/apple-touch-icon-iphone-plus.png" "$source_dir/source.png"
    host chown 1000:1000 "$source_dir/source.png"
    original=$(host sha256sum "$source_dir/source.png")
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"TIMEZONE","value":"Europe/Berlin"}]' \
      --folderAccess '[{"id":"photo-import","sourcePath":"/Home/Lychee-import"}]' >/dev/null
    for attempt in {1..90}; do
      if host docker exec "$worker" test -s /import/source.png 2>/dev/null; then break; fi
      sleep 2
    done
  else
    for attempt in {1..60}; do
      [[ $(photo_count) == 2 ]] && break
      sleep 2
    done
    test "$(photo_count)" = 2
    test "$original" = "$(host sha256sum "$source_dir/source.png")"
    host docker exec -u 1000 "$web" sh -ec 'test "$(find /app/public/uploads -type f -size +0c | wc -l)" -ge 2'
    if [[ $phase == import ]]; then
      umbrel apps.stop.mutate --appId "$app" >/dev/null
      umbrel apps.start.mutate --appId "$app" >/dev/null
    fi
  fi
done
echo "Verified Lychee on native $arch"
