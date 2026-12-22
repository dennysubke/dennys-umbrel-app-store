#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "typetype check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-typetype
fixture="$RUNNER_TEMP/typetype"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec typetype-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec typetype-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28402([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-typetype/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install TypeType'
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
       timeout 12 docker exec typetype-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28402' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n typetype-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

member_pass=$(openssl rand -hex 18)
echo "::add-mask::$member_pass"
check_app() {
  local name image service attempt
  for service in db cache token live downloader server web; do
    name="${app}_${service}_1"
    for attempt in {1..60}; do
      if host docker inspect "$name" 2>/dev/null |
        jq -e '.[0].State | .Running and ((.Health.Status // "healthy") == "healthy")' >/dev/null; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] |
      .State.Running and ((.State.Health.Status // "healthy") == "healthy") and
      (.HostConfig.PortBindings | length == 0) and
      (.HostConfig.Privileged | not) and .HostConfig.IpcMode != "host" and
      all(.Mounts[]; .Source != "/" and (.Source | endswith("docker.sock") | not))' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    echo "$service started on $arch"
  done
  test "$(host docker network inspect "${app}_storage" -f '{{.Internal}}')" = true
  for service in db cache; do
    host docker inspect "${app}_${service}_1" |
      jq -e '.[0].NetworkSettings.Networks | keys == ["denny-typetype_storage"]' >/dev/null
  done
  host docker exec "${app}_db_1" psql -U postgres -Atc \
    "SELECT count(*) FROM pg_roles WHERE rolname IN ('typetype','downloader') AND NOT rolsuper" | grep -Fxq 2
  host docker exec "${app}_downloader_1" sh -ec 'test -w /app/data && test "$(id -u)" = 1000'
  host docker exec "${app}_token_1" bun -e 'console.log(await (await fetch("http://downloader:18093/health/deep")).text())' |
    jq -e '.checks | .postgres == "ok" and .dragonfly == "ok" and .artifact == "ok"' >/dev/null
  printf '%s\n%s\n' "$password" "$member_pass" | python3 -u .github/tests/typetype/browser.py "$domain" "$1"
}

check_app install

# Seed a completed local download only on this disposable host. This tests
# real database restoration, storage paths and streaming without a provider.
docker exec -i typetype-host docker exec -i "${app}_downloader_1" sh -ec '
  mkdir -p /app/data/artifacts/fixture
  cat > /app/data/artifacts/fixture/sample.webm
' < .github/tests/opencut/sample.webm
docker exec -i typetype-host docker exec -i "${app}_db_1" \
  psql -v ON_ERROR_STOP=1 -U downloader -d typetype_downloader <<'SQL'
INSERT INTO downloader_jobs
  (id, cache_key, url, status, title, options, progress, artifact, storage, queued_at, finished_at)
VALUES
  ('fixture', 'fixture', 'https://example.invalid/sample.webm', 'done', 'Sample', '{}', '{}',
   '/app/data/artifacts/fixture/sample.webm', 'local', now(), now());
SQL
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
