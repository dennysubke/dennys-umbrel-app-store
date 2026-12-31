#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "arm check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-automatic-ripping-machine
fixture="$RUNNER_TEMP/arm"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec arm-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec arm-host umbreld client "$@"; }


version=2.25.0
target=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
[[ -n $target && $target != "$version" ]]
phases=(install upgrade restart)
# Test the upgrade from the exact published package with data already present.
baseline=6161bd6a3e696717568b2ecec24a9b578776cc65
git fetch -q --depth=1 origin "$baseline"
git archive "$baseline" "$app" umbrel-app-store.yml | tar -xf - -C "$repo"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install arm'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' arm-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name arm-repo --network container:arm-host \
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
       timeout 12 docker exec arm-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    boot_errors
    grep -iE 'error|fail|denied|invalid|missing|unable' "$fixture/install.log" | grep -Eiv 'key|token|password|seed|auth|secret|cookie|credential' | tail -8 | cut -c1-220 || true
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18999' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n arm-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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
    if [[ $(host docker inspect -f '{{.State.Status}}' "$name" 2>/dev/null || echo unknown) == exited ]]; then break; fi
    sleep 2
  done
  host docker logs "$name" 2>&1 | grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' | tail -35 | cut -c1-210 || true
  echo "$name did not become healthy" >&2
  return 1
}

service="${app}_web_1"
for phase in "${phases[@]}"; do
  echo "Checking $phase on arm $version"
  umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" \
    'any(.[]; .id == $id and .version == $v and .appProxyAuth.enabled)' >/dev/null
  wait_for_service "$service"
  for instance in $(host docker ps -q --filter "label=com.docker.compose.project=$app"); do
    image=$(host docker inspect -f '{{.Image}}' "$instance")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$instance" | jq -e '.[0] | .State.Running and (.HostConfig.Privileged | not)' >/dev/null
  done
  image=$(host docker inspect -f '{{.Image}}' "$service")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$service" | jq -e '.[0] | .State.Running and (.HostConfig.PortBindings | length == 0)' >/dev/null
  host docker inspect "$service" | jq -e '.[0] | .Config.User=="1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Devices | length == 0) and
    (.Mounts | all(.Destination != "/run/udev/data"))' >/dev/null
  host docker exec "$service" sh -ec '
    test -s /home/arm/db/arm.db
    test -s /etc/arm/config/arm.yaml
    for d in /home/arm/music /home/arm/media/completed /etc/arm/config /home/arm/db; do
      if [ "$1" = install ]; then echo test > "$d/ci-check"; fi
      test "$(cat "$d/ci-check")" = test
    done' app "$phase"
  app_pass=$(jq -er '.credentials.password' <<< "$details")
  echo "::add-mask::$app_pass"
  printf '%s\n%s\n' "$password" "$app_pass" | python3 -u .github/tests/automatic-ripping-machine/browser.py "$domain"
  if [[ $phase == install ]]; then
    cp -R "$app/." "$repo/$app/"
    git -C "$repo" add "$app"
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "Offer ARM $target"
    store_url=$(cat "$fixture/url")
    umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
    umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
    umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$target" \
      'any(.[]; .id == $id and .version == $v)' >/dev/null
    umbrel apps.update.mutate --appId "$app" >/dev/null
    version=$target
  elif [[ $phase == upgrade ]]; then
    launcher=$(host docker inspect "$service" | jq -er '.[0].Mounts[] | select(.Destination=="/opt/umbrel-arm.py").Source')
    [[ $launcher == */"$app"/launcher.py ]]
    host test -s "${launcher%/*}/pair.yml"
    host docker logs "$service" 2>&1 | grep -F 'ARM drive check: no-sr-devices'
    # Separate container with no real drives or data, using the upgraded launcher and ARM image.
    docker exec -i arm-host docker run --rm -i --network none --read-only --cap-drop ALL \
      --security-opt=no-new-privileges --user 1000:1000 -w /home/arm -e HOME=/home/arm \
      --tmpfs /home/arm:uid=1000,gid=1000 --tmpfs /etc/arm/config:uid=1000,gid=1000 --tmpfs /tmp \
      --mount "type=bind,src=$launcher,dst=/opt/umbrel-arm.py,readonly" \
      --entrypoint /bin/python3 "$image" -I -B -u - < .github/tests/automatic-ripping-machine/simulated_ui.py
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified ARM 2.25.0 to $version and restart on native $arch"
