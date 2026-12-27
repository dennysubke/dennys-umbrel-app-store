#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "photofield check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-photofield
fixture="$RUNNER_TEMP/photofield"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec photofield-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec photofield-host umbreld client "$@"; }

cp umbrel-app-store.yml "$repo/"
cp -r "$app" "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install photofield'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' photofield-host)
[[ $host_ip =~ ^10\.211\.77\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name photofield-repo --network container:photofield-host \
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
       timeout 12 docker exec photofield-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18962' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n photofield-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

unset details
web=${app}_web_1
source_dir=/home/umbrel/umbrel/home/Photofield

for phase in empty scan restart; do
  echo "Testing $phase on $arch"
  umbrel apps.list.query | jq -e --arg id "$app" 'any(.[]; .id == $id and .appProxyAuth.enabled)' >/dev/null
  for attempt in {1..90}; do
    [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]] && break
    sleep 2
  done
  if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web") != healthy ]]; then
    host docker logs "$web" 2>&1 | grep -Ei 'error|failed|cannot|denied|unable|not found|read-only' |
      grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed' | tail -15 | cut -c1-160 || true
    exit 1
  fi
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$web" | jq -e '.[0] | .State.Running and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    .HostConfig.ReadonlyRootfs and .Config.User == "1000:1000" and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-photofield_frontend"]) and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    any(.Mounts[]; .Destination == "/app/data/configuration.yaml" and (.RW | not))' >/dev/null
  host docker network inspect "${app}_frontend" | jq -e '.[0].Internal' >/dev/null
  if [[ $phase == empty ]]; then
    host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination != "/app/photos")' >/dev/null
  else
    host docker inspect "$web" | jq -e 'any(.[0].Mounts[]; .Destination == "/app/photos" and (.RW | not))' >/dev/null
    host docker exec "$web" sh -ec '
      test -s /app/photos/Trip/lake.png
      test -s /app/photos/forest.png
      if touch /app/photos/should-not-exist 2>/dev/null; then exit 1; fi
    '
  fi

  printf '%s\n' "$password" | python3 -u .github/tests/photofield/browser.py "$domain" "$phase" "$fixture"
  case $phase in
    empty)
      umbrel files.createDirectory.mutate --path /Home/Photofield >/dev/null
      umbrel files.createDirectory.mutate --path /Home/Photofield/Trip >/dev/null
      # Use the running host's mount namespace to reach Umbrel Files.
      for photo in forest.png Trip/lake.png; do
        docker exec -i --user 1000:1000 photofield-host sh -ec 'cat > "$1"' sh \
          "$source_dir/$photo" < "$fixture/${photo##*/}"
      done
      original=$(host sha256sum "$source_dir/forest.png" "$source_dir/Trip/lake.png")
      umbrel apps.setSettings.mutate --appId "$app" \
        --environment '[]' --folderAccess '[{"id":"photo-library","sourcePath":"/Home/Photofield"}]' >/dev/null
      ;;
    scan)
      umbrel apps.stop.mutate --appId "$app" >/dev/null
      umbrel apps.start.mutate --appId "$app" >/dev/null
      ;;
    restart)
      test "$original" = "$(host sha256sum "$source_dir/forest.png" "$source_dir/Trip/lake.png")"
      ;;
  esac
done
echo "Verified HTTPS, read-only originals, timeline, filename search and saved favorites on native $arch"
