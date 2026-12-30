#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "kicad check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-kicad
fixture="$RUNNER_TEMP/kicad"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec kicad-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec kicad-host umbreld client "$@"; }


target=10.0.8
version=$target
phases=(install restart)
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  cp -r "previous/$app" "$repo/"
  version=10.0.8
  phases=(install upgrade restart)
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install kicad'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' kicad-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name kicad-repo --network container:kicad-host \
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
       timeout 12 docker exec kicad-host umbreld client user.exists.query >/dev/null 2>&1; then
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
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 6840' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n kicad-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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

service="${app}_web_1"
for phase in "${phases[@]}"; do
  if [[ $phase == upgrade ]]; then
    git -C "$repo" rm -qr -- "$app"
    cp -R "$app" "$repo/$app"
    git -C "$repo" add "$app"
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "Offer kicad $target"
    store_url=$(cat "$fixture/url")
    umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
    umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
    umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$target" 'any(.[]; .id == $id and .version == $v)' >/dev/null
    umbrel apps.update.mutate --appId "$app" >/dev/null
    version=$target
  fi
  echo "Checking $phase on kicad $version"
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
  host docker exec -u abc -e HOME=/config "$service" sh -ec '
    cd /exchange
    if [ "$1" = install ]; then
      echo "{}" > sensor.kicad_pro
      cat > sensor.kicad_pcb <<EOF
(kicad_pcb (version 20221018) (generator pcbnew)
(general (thickness 1.6)) (paper "A4")
(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (37 "F.SilkS" user "F.Silkscreen") (44 "Edge.Cuts" user))
(gr_rect (start 100 80) (end 160 114) (layer "Edge.Cuts") (width 0.1) (fill none))
(gr_text "SENSOR HUB   /   REV A" (at 130 85) (layer "F.SilkS") (effects (font (size 2 2) (thickness 0.32))))
(segment (start 109 91) (end 136 91) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 136 91) (end 142 97) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 142 97) (end 151 97) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 109 94) (end 133 94) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 133 94) (end 139 100) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 139 100) (end 151 100) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 109 97) (end 130 97) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 130 97) (end 136 103) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 136 103) (end 151 103) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 109 100) (end 127 100) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 127 100) (end 133 106) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 133 106) (end 151 106) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 109 103) (end 124 103) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 124 103) (end 130 109) (width 0.7) (layer "F.Cu") (net 0))
(segment (start 130 109) (end 151 109) (width 0.7) (layer "F.Cu") (net 0))
(footprint "Header" (layer "F.Cu") (at 109 91) (pad "1" thru_hole circle (at 0 0) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "2" thru_hole circle (at 0 3) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "3" thru_hole circle (at 0 6) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "4" thru_hole circle (at 0 9) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "5" thru_hole circle (at 0 12) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask")))(footprint "Header" (layer "F.Cu") (at 151 97) (pad "1" thru_hole circle (at 0 0) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "2" thru_hole circle (at 0 3) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "3" thru_hole circle (at 0 6) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "4" thru_hole circle (at 0 9) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))(pad "5" thru_hole circle (at 0 12) (size 2 2) (drill 1) (layers "*.Cu" "*.Mask"))))
EOF
    fi
    kicad-cli version
    kicad-cli pcb export svg --layers F.Cu,Edge.Cuts,F.Silkscreen --mode-single -o "$1.svg" sensor.kicad_pcb
    test -s "$1.svg"' app "$phase"
  printf '%s\n' "$password" | python3 -u .github/tests/kicad/browser.py "$domain" "$phase" "$fixture" "$version"

  if [[ $phase != restart && $version == "$target" ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified kicad on native $arch"
