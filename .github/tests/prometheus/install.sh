#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "prometheus check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-prometheus
fixture="$RUNNER_TEMP/prometheus"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec prometheus-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec prometheus-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18623([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-prometheus/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install prometheus'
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
       timeout 12 docker exec prometheus-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.port == 18623' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n prometheus-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
ready() {
  local image
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$web" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    .Config.User == "1000:1000" and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/prometheus" and .RW) and
    any(.Mounts[]; .Destination == "/etc/prometheus" and (.RW | not))' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker exec "$web" /bin/promtool check config /etc/prometheus/prometheus.yml
}
browse() {
  echo "Testing $1 on $arch"
  printf '%s' "$password" | python3 -u .github/tests/prometheus/browser.py "$domain" "$1" "$fixture"
}

ready
# Run rule unit tests using the installed version of promtool.
image=$(host docker inspect -f '{{.Config.Image}}' "$web")
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=128m,mode=1777 --entrypoint /bin/promtool \
  -v "$PWD/denny-prometheus/config:/workspace/denny-prometheus/config:ro" \
  -v "$PWD/.github/tests/prometheus:/workspace/.github/tests/prometheus:ro" \
  "$image" test rules /workspace/.github/tests/prometheus/rules.yml
browse initial

folder=/home/umbrel/umbrel/home/Monitoring
umbrel files.createDirectory.mutate --path /Home/Monitoring >/dev/null
host sh -ec 'echo read-only > "$1/marker" && chown 1000:1000 "$1/marker"' sh "$folder"
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"monitoring-files","sourcePath":"/Home/Monitoring"}]' >/dev/null
for attempt in {1..60}; do
  if host docker exec "$web" test -r /etc/prometheus/extra/marker 2>/dev/null; then break; fi
  sleep 2
done
ready
host docker inspect "$web" | jq -e 'any(.[0].Mounts[]; .Destination=="/etc/prometheus/extra" and .RW==false)' >/dev/null
# Use loopback for all fixtures. Files appear after the server is ready.
printf '%s\n' '- targets: ["127.0.0.1:9090"]' '  labels: {site: lab}' > "$fixture/targets.yml"
cat > "$fixture/rules.yml" <<'RULES'
groups:
  - name: Lab
    rules:
      - record: lab:exporters:up
        expr: sum(up{site="lab"})
RULES
for file in targets.yml rules.yml; do
  # Create files inside umbrelOS so its own mounted Home folder is used.
  docker exec -i prometheus-host sh -ec '
    cat > "$1.tmp"
    chown 1000:1000 "$1.tmp"
    mv "$1.tmp" "$1"
  ' sh "$folder/$file" < "$fixture/$file"
  host docker exec "$web" test -r "/etc/prometheus/extra/$file"
done
browse connected
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready
browse restart

umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[]' >/dev/null
for attempt in {1..60}; do
  if host docker exec "$web" test ! -e /etc/prometheus/extra/marker 2>/dev/null; then break; fi
  sleep 2
done
ready
host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination!="/etc/prometheus/extra")' >/dev/null
host test -s "$folder/targets.yml"
browse disconnected
if host docker logs "$web" 2>&1 | grep -q 'level=ERROR'; then
  echo 'Errors found in Prometheus logs' >&2
  exit 1
fi
echo "Verified Prometheus on $arch"
