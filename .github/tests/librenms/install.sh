#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "librenms check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-librenms
fixture="$RUNNER_TEMP/librenms"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec librenms-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec librenms-host umbreld client "$@"; }


target=26.12.2
version=$target
phases=(install restart)
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  cp -r "previous/$app" "$repo/"
  version=26.12.2
  phases=(install upgrade restart)
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install librenms'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' librenms-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name librenms-repo --network container:librenms-host \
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
       timeout 12 docker exec librenms-host umbreld client user.exists.query >/dev/null 2>&1; then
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
umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1 &
installer=$!
for i in {1..37};do
  sleep 12
  host docker ps -a --filter name=denny-librenms --format '{{.Names}} {{.Status}}' | cut -c1-90
  for svc in web db dispatcher redis prepare;do
    c="${app}_${svc}_1"
    { host docker logs --tail 60 "$c" 2>&1;host docker inspect -f '{{json .State.Health}}' "$c" 2>/dev/null; } | grep -Eio 'App proxy not available|Cannot find|Permission denied|Operation not permitted|No such file|Read-only file system|ERROR: Failed to connect|[a-zA-Z]+Exception|Database ready|Enabling First Run Wizard|Updating database schema|Clear cache|Setting Nginx configuration|Dispatcher configuration ready|Access denied|Unknown database|Unknown column|is not running|is accessible|Unknown option|could not be resolved|could not resolve|Connection refused|failed to open|not found|not writable|not allowed|fatal error|unhealthy|not ready|invalid argument|could not connect|timed out|invalid password|Bad Gateway|too many redirects|connection reset|command not found|unexpected end|InvalidArgument|failed to start|not started|refused|not permitted|503 Service|500 Internal|404 Not|permission error' |sort -u | xargs -r echo "$svc" || true
  done
  kill -0 "$installer" 2>/dev/null || break
done
grep -Eio 'unhealthy|failed to start|exited|timeout|pull access denied|toomanyrequests|context deadline exceeded|not found|error response from daemon|no space left|not permitted|failed to resolve|permission denied|manifest unknown' "$fixture/install.log" |sort -u || true
wait "$installer"
