#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "andesine check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-andesine
fixture="$RUNNER_TEMP/andesine"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec andesine-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec andesine-host umbreld client "$@"; }

version=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install andesine'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' andesine-host)
[[ $host_ip =~ ^10\.211\.77\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name andesine-repo --network container:andesine-host \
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
       timeout 12 docker exec andesine-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    echo "Install failed. Diagnostic categories on the empty CI host"
    grep -Eio 'unhealthy|permission denied|no matching manifest|not found|timed? out|connection refused|is not set|cannot start|pull access denied|invalid [a-z]+|missing [a-z]+|unsupported [a-z]+|failed to [a-z]+|operation not permitted' "$fixture/install.log" | sort -u || true
    host docker ps -a --filter name=denny-andesine --format '{{.Names}} {{.Status}}' || true
    for service in postgres search garage redis queue backend web worker gateway; do
      host docker logs --tail 60 "${app}_${service}_1" 2>&1 | grep -Ei 'error|unhealthy|denied|fatal|exception|cannot|failed|unsupported|not found|refused|already in use' |
        grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer|ENCRYPTION' |
        sed -E 's/[a-zA-Z0-9_-]{20,}/[redacted]/g' | head -6 | cut -c1-180 || true
    done
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18897' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n andesine-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

login=$(jq -er '.credentials.password | select(length >= 8)' <<< "$details")
echo "::add-mask::$login"
for phase in install restart; do
  echo "Checking $phase on Andesine $version ($arch)"
  umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" '
    any(.[]; .id == $id and .version == $v and .appProxyAuth.enabled)' >/dev/null
  for unit in postgres redis queue search backend web gateway; do
    wait_for_service "${app}_${unit}_1"
  done
  for unit in web backend worker gateway postgres redis queue search garage; do
    container="${app}_${unit}_1"
    host docker inspect "$container" | jq -e '.[0] |
      .State.Running and .Config.User == "1000:1000" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not)' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  printf '%s\n%s\n' "$password" "$login" | python3 -u .github/tests/andesine/browser.py "$domain" "$phase" || {
    echo "Component health on this disposable CI installation"
    host docker ps -a --filter name=denny-andesine --format '{{.Names}} {{.Status}}' || true
    for component in backend worker garage gateway; do
      printf '%s\n' "$component"
      host docker logs --tail 260 "${app}_${component}_1" 2>&1 |
        grep -Eio 'ImageMagick|sharp|NoSuchBucket|NoSuchKey|InvalidAccessKeyId|SignatureDoesNotMatch|InvalidArgument|InvalidRequest|AccessDenied|BadRequest|Unauthorized|ETIMEDOUT|ECONNREFUSED|ECONNRESET|ENOTFOUND|EACCES|EAI_AGAIN|ERR_[A-Z_]+|[A-Za-z]+Error|error [0-9]{3}|HTTP/[12].[01] [0-9]{3}|connection refused|permission denied|no such file|read-only file system|fetch failed|database is locked|GET /workspaces|PUT /workspaces|GET /staging|PUT /staging|failed to [a-z]+|not found' |
        sort | uniq -c | head -32 || true
    done
    host docker exec "${app}_postgres_1" psql -U andesine -d andesine -Atc "select status,count(*) from assets group by status" || true
    exit 1
  }
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Andesine on native $arch"
