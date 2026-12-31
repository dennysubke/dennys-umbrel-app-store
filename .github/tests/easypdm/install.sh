#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "easypdm check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-easypdm
fixture="$RUNNER_TEMP/easypdm"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec easypdm-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec easypdm-host umbreld client "$@"; }


target=27.1.1
version=$target
phases=(install restart)
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  cp -r "previous/$app" "$repo/"
  version=27.1.1
  phases=(install upgrade restart)
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install easypdm'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' easypdm-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name easypdm-repo --network container:easypdm-host \
  --user "$(id -u):$(id -g)" --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$fixture/repositories:/fixture/repositories:ro" -v "$fixture/node_modules:/fixture/node_modules:ro" \
  -v "$fixture/url:/fixture/url" -v "$PWD/.github/tests/putzonaut/umbrel-git-server.cjs:/server.cjs:ro" \
  node:26.13.1-bookworm@sha256:893ea48106e988a5f91e69629d6472600daa9d0494adf7db87eb0b886ce82255 \
  node /server.cjs /fixture
# Only inspect the empty, disposable test host. Never dump a configured host's logs.
boot_errors() {
  host journalctl -u umbrel --no-pager -o cat -n 180 |
    grep -Ei 'error|exception|denied|cannot|failed to|unsupported|not found|refused|already in use|^ *at ' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -32 | cut -c1-220 || true
}
wait_for_umbrel() {
  local deadline=$((SECONDS + $1))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null "http://$host_ip/" 2>/dev/null &&
       timeout 12 docker exec easypdm-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel 85; then
  echo 'The empty test host is still unavailable. Checking services before a restart.'
  host systemctl is-active docker umbrel avahi-daemon || true
  host systemctl show umbrel -p NRestarts -p ExecMainStatus || true
  boot_errors
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel 45; then
    host systemctl --failed --no-pager || true
    boot_errors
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
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
service="${app}_web_1"
for i in {1..35}; do
  state=$(host docker inspect -f '{{.State.Status}}:{{.RestartCount}}:{{if .State.Health}}{{.State.Health.Status}}{{end}}' "$service" 2>/dev/null || true)
  if [[ $state == *:healthy || $state == *:2:* || $state == restarting:* ]]; then break; fi
  sleep 3
done
for role in postgres prepare web app_proxy; do
  name="${app}_${role}_1"
  printf '%s: ' "$role"
  host docker inspect -f '{{.State.Status}}:{{.RestartCount}}:{{.State.ExitCode}}:{{if .State.Health}}{{.State.Health.Status}}{{end}}' "$name" || true
  host docker logs --tail 150 "$name" 2>&1 | grep -Eo '([a-zA-Z]+\.)*[a-zA-Z]+Exception|[0-9A-Z]{5}: |permission denied|Permission denied|Connection refused|Name or service not known|command not found|[Pp]assword authentication failed|Now listening|MigrationRunner|already exists|does not exist|syntax error|could not translate|Read-only file system|[Ff]atal|No such file or directory|invalid reference|Unhandled exception|[Ll]ine [0-9]+|[Ff]ailed to connect|[Aa]ccess to the path|is not allowed|cannot open|\b[A-Z]+ERROR\b' | sort | uniq -c || true
done
host docker exec "$service" bash -c 'id; stat -c "%u:%g %a" /data; command -v awk; getent ahostsv4 app_proxy >/dev/null && echo resolved; exec 3<>/dev/tcp/127.0.0.1/8080; printf "GET / HTTP/1.0\r\nHost: localhost\r\n\r\n" >&3; read -r reply <&3; echo "${reply:0:12}"' || true
host docker exec "${app}_postgres_1" psql -d pdm -U postgres -Atqc 'select count(*) from users' || true
