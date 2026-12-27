#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "onwatch check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-onwatch
fixture="$RUNNER_TEMP/onwatch"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec onwatch-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec onwatch-host umbreld client "$@"; }

cp umbrel-app-store.yml "$repo/"
cp -r "$app" "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install onwatch'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' onwatch-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name onwatch-repo --network container:onwatch-host \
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
       timeout 12 docker exec onwatch-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 9211' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n onwatch-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

initial=$(jq -er '.credentials | select(.username == "admin") | .password | select(length >= 32)' <<< "$details")
echo "::add-mask::$initial"
unset details
web=${app}_web_1
source_dir=/home/umbrel/umbrel/home/Usage
for phase in install import restart; do
  echo "Testing $phase on $arch"
  umbrel apps.list.query | jq -e --arg id "$app" 'any(.[]; .id == $id and .appProxyAuth.enabled)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$web" | jq -e '.[0] | .State.Running and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    .HostConfig.ReadonlyRootfs and .Config.User == "1000:1000" and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-onwatch_frontend"]) and
    any(.Mounts[]; .Destination == "/data" and .RW)' >/dev/null
  if [[ $phase == install ]]; then
    host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination != "/data/api-integrations")' >/dev/null
  else
    host docker inspect "$web" | jq -e 'any(.[0].Mounts[]; .Destination == "/data/api-integrations" and (.RW | not))' >/dev/null
  fi
  printf '%s\n%s\n' "$password" "$initial" | python3 -u .github/tests/onwatch/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel files.createDirectory.mutate --path /Home/Usage >/dev/null
    python3 .github/tests/onwatch/events.py | docker exec -i --user 1000:1000 onwatch-host sh -ec \
      'set -C; cat > "$1/events.jsonl"' sh "$source_dir"
    original=$(host sha256sum "$source_dir/events.jsonl" | cut -d ' ' -f1)
    umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"usage-logs","sourcePath":"/Home/Usage"}]' >/dev/null
  elif [[ $phase == import ]]; then
    test "$original" = "$(host sha256sum "$source_dir/events.jsonl" | cut -d ' ' -f1)"
  else
    test "$original" = "$(host sha256sum "$source_dir/events.done" | cut -d ' ' -f1)"
  fi
  if [[ $phase != restart ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    if [[ $phase == import ]]; then
      # Prove the next start loads SQLite history, even after the writer rotated its file.
      host mv "$source_dir/events.jsonl" "$source_dir/events.done"
    fi
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified HTTPS, authentication, settings and persistent JSONL usage on native $arch"
