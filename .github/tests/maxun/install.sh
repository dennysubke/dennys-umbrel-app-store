#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "maxun check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-maxun
fixture="$RUNNER_TEMP/maxun"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec maxun-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec maxun-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])28422([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-maxun/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Maxun'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' maxun-host)
[[ $host_ip =~ ^10\.211\.64\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name maxun-repo --network container:maxun-host \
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
       timeout 12 docker exec maxun-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28422' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n maxun-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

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

maxun_password=$(openssl rand -hex 24)
echo "::add-mask::$maxun_password"
for phase in install restart; do
  for svc in postgres minio browser backend frontend web; do
    name="${app}_${svc}_1"
    wait_for_service "$name"
    host docker inspect "$name" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      all(.Mounts[]; .Source != "/var/run/docker.sock" and .Source != "/var/run/dbus")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    if [[ $svc != postgres ]]; then
      host docker inspect "$name" | jq -e '.[0] |
        .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
        .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges"))' >/dev/null
    fi
  done
  for net in database objects entry ui api; do
    host docker network inspect "${app}_$net" | jq -e '.[0].Internal' >/dev/null
  done
  host docker exec "${app}_backend_1" node -e '
    const assert = require("node:assert/strict"), e = process.env
    assert.match(e.ENCRYPTION_KEY, /^[a-f0-9]{64}$/i)
    assert.equal(new Set([e.DB_PASSWORD,e.MINIO_SECRET_KEY,e.JWT_SECRET,e.SESSION_SECRET,e.ENCRYPTION_KEY,e.BROWSER_SERVICE_TOKEN]).size,6)
    assert.equal(e.MAXUN_TELEMETRY,"false")
    assert.equal(e.ALLOW_PRIVATE_NAVIGATION_URLS,"false")
    assert.equal(e.WORKER_CONCURRENCY,process.argv[1]==="install" ? "2" : "1")
    assert.equal(e.MINIO_PUBLIC_URL,"https://"+process.argv[2]+":28422")
    ;(async()=>{
      const url="http://browser:3002/health"
      const publicStatus=await (await fetch(url)).json()
      assert.equal(publicStatus.status,"healthy")
      assert(!publicStatus.wsEndpoint)
      const details=await (await fetch(url,{headers:{Authorization:"Bearer "+e.BROWSER_SERVICE_TOKEN}})).json()
      assert(details.wsEndpoint.startsWith("ws://browser:3001/"))
    })().catch(()=>process.exit(1))' "$phase" "$domain"
  printf '%s\n%s\n' "$password" "$maxun_password" | python3 -u .github/tests/maxun/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"WORKER_CONCURRENCY","value":"1"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Maxun verified on native $arch"
