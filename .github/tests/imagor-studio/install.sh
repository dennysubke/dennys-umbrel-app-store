#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "imagor-studio check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-imagor-studio
fixture="$RUNNER_TEMP/imagor-studio"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec imagor-studio-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec imagor-studio-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28415([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-imagor-studio/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Imagor Studio'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' imagor-studio-host)
[[ $host_ip =~ ^10\.211\.57\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name imagor-studio-repo --network container:imagor-studio-host \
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
       timeout 12 docker exec imagor-studio-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28415' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n imagor-studio-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

web=${app}_web_1
account="Aa9!$(openssl rand -hex 13)"
echo "::add-mask::$account"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null


wait_for_app() {
  for attempt in {1..80}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then return 0; fi
    sleep 2
  done
  echo 'Imagor Studio did not become healthy' >&2
  return 1
}
wait_for_app
host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination != "/app/gallery/Umbrel-Photos")' >/dev/null
# A two-color 160 x 80 PNG makes rotation measurable on both architectures.
echo 'iVBORw0KGgoAAAANSUhEUgAAAKAAAABQAQMAAACkk+x3AAAABlBMVEVTSKL/wowDxk+6AAAAHUlEQVQ4y2NggIP/cMAwKjgqOCo4KjgqOCpIX0EAzXkdDrDeaMgAAAAASUVORK5CYII=' | base64 -d > "$fixture/sample.png"
umbrel files.createDirectory.mutate --path /Home/StudioSources >/dev/null
source_path=/home/umbrel/umbrel/home/StudioSources/Coast.png
# Write through the running Umbrel host so its mounted home directory is visible.
docker exec -i --user 1000:1000 imagor-studio-host sh -ec 'cat > "$1"' sh "$source_path" <"$fixture/sample.png"
host cat "$source_path" | cmp - "$fixture/sample.png"
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"VIPS_CACHE_SIZE","value":"67108864"}]' \
  --folderAccess '[{"id":"existing-photos","sourcePath":"/Home/StudioSources"}]' >/dev/null

for phase in install restart; do
  for attempt in {1..45}; do
    if host docker exec "$web" test -s /app/gallery/Umbrel-Photos/Coast.png 2>/dev/null; then break; fi
    sleep 2
  done
  wait_for_app
  host docker inspect "$web" | jq -e '.[0] |
    .State.Health.Status == "healthy" and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    any(.Mounts[]; .Destination == "/app/gallery" and .RW) and
    any(.Mounts[]; .Destination == "/app/gallery/Umbrel-Photos" and .RW == false) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    (.NetworkSettings.Networks | keys == ["denny-imagor-studio_studio"])' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker exec "$web" sh -ec '
    test -s /app/data/imagor-studio.db
    test -n "$JWT_SECRET" && test -n "$IMAGOR_SECRET"
    test "$JWT_SECRET" != "$IMAGOR_SECRET"
    test "$VIPS_CACHE_SIZE" = 67108864
    test -w /app/gallery
    test -r /app/gallery/Umbrel-Photos/Coast.png
    if touch /app/gallery/Umbrel-Photos/unwanted.png 2>/dev/null; then exit 1; fi
    curl -fsS http://127.0.0.1:8000/health
  ' | jq -e '.status == "ok"' >/dev/null

  printf '%s\n%s\n' "$password" "$account" | \
    xvfb-run -a python3 -u .github/tests/imagor-studio/browser.py "$domain" "$phase" "$fixture/sample.png"
  host docker exec "$web" cat /app/gallery/Postcard.png | cmp - "$fixture/sample.png"
  host cat "$source_path" | cmp - "$fixture/sample.png"
  host docker exec "$web" cat /app/gallery/Portrait.imagor.json | \
    jq -e '.sourceImagePath == "Postcard.png" and .transformations.rotation == 90' >/dev/null
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Imagor Studio on native $arch"
