#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "receipt-wrangler check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-receipt-wrangler
fixture="$RUNNER_TEMP/receipt-wrangler"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec receipt-wrangler-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec receipt-wrangler-host umbreld client "$@"; }

cp umbrel-app-store.yml "$repo/"
cp -r "$app" "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install receipt-wrangler'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' receipt-wrangler-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name receipt-wrangler-repo --network container:receipt-wrangler-host \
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
       timeout 12 docker exec receipt-wrangler-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    echo "Install failed"
    grep -Ei 'error|failed|denied|invalid|not found' "$fixture/install.log" | grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed' | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -10 | cut -c1-160 || true
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18532' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n receipt-wrangler-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

initial=$(jq -er '.credentials | select(.username == "admin") | .password | select(length >= 32)' <<< "$details")
echo "::add-mask::$initial"
unset details
web=${app}_web_1
changed=$(openssl rand -hex 21)
echo "::add-mask::$changed"
for phase in install restart; do
  echo "Testing $phase on $arch"
  umbrel apps.list.query | jq -e --arg id "$app" 'any(.[]; .id == $id and .appProxyAuth.enabled)' >/dev/null
  for service in web redis db; do
    name=${app}_${service}_1
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$name" | jq -e '.[0] | .State.Running and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      .HostConfig.ReadonlyRootfs and .Config.User == "1000:1000" and
      .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.NetworkSettings.Networks | keys | all(startswith("denny-receipt-wrangler_")))' >/dev/null
  done
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  for try in {1..75}; do
    [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web") == healthy ]] && break
    sleep 2
  done
  if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web") != healthy ]]; then
    host docker logs "$web" 2>&1 | grep -Ei 'nginx|failed|cannot|error|denied|not found|No such|timed out' |
      grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed' |
      sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -12 | cut -c1-160 || true
    exit 1
  fi
  printf '%s\n%s\n%s\n' "$password" "$initial" "$changed" | python3 -u .github/tests/receipt-wrangler/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified HTTPS, logins, receipt attachment, changed password and persistence on native $arch"
