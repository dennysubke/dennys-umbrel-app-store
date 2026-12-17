#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "HandBrake check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-handbrake
container=${app}_web_1
fixture="$RUNNER_TEMP/handbrake"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec handbrake-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec handbrake-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18491([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-handbrake/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install HandBrake'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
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
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18491' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n handbrake-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
wait_ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null &&
       web pgrep -f '/usr/bin/ghb|^ghb' >/dev/null; then return; fi
    sleep 3
  done
  return 1
}
desktop() {
  printf '%s' "$password" | python3 -u .github/tests/handbrake/browser.py "$domain" "$arch"
}
wait_ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
actual=$(host docker inspect -f '{{.Config.Image}}' "$container")
case "$arch" in
  amd64) [[ $actual == jlesage/handbrake:* ]] ;;
  arm64) [[ $actual == junkerderprovinz/handbrake:* ]] ;;
esac
grep -Fqx "    image: $actual" "$app/images.yml.template"
version=$(web HandBrakeCLI --version 2>&1 | grep -E "^HandBrake [0-9]")
echo "$version"
case "$arch" in
  amd64) [[ $version == *"HandBrake 1.11.2"* ]] ;;
  arm64) [[ $version == *"HandBrake 1.11.0"* ]] ;;
esac
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-handbrake_handbrake"]) and
  any(.Mounts[]; .Destination=="/storage" and .RW==false) and
  any(.Mounts[]; .Destination=="/watch" and .RW) and
  any(.Mounts[]; .Destination=="/output" and .RW) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$"))' >/dev/null
desktop
media=/home/umbrel/umbrel/home/Downloads/HandBrake
for sub in Watch Input Output; do
  host test -d "$media/$sub"
  docker exec --user 1000:1000 handbrake-host test -w "$media/$sub"
done
test "$(web printenv AUTOMATED_CONVERSION_KEEP_SOURCE)" = 1
test "$(web printenv AUTOMATED_CONVERSION_OVERWRITE_OUTPUT)" = 0
test "$(web printenv WEB_TERMINAL)" = 0
ffmpeg -v error -f lavfi -i testsrc2=size=352x198:rate=24 -f lavfi -i sine=sample_rate=48000 \
  -t 14 -c:v libx264 -preset ultrafast -threads 2 -c:a aac "$fixture/coast.mkv"
for target in Input Watch; do
  docker exec -i --user 1000:1000 handbrake-host sh -c 'cat > "$1"' sh "$media/$target/coast.mkv" < "$fixture/coast.mkv"
done
web test -s /storage/coast.mkv
if host docker exec -u 1000:1000 "$container" touch /storage/no-write 2>/dev/null; then exit 1; fi
for attempt in {1..90}; do
  if host test -s "$media/Output/coast.mp4"; then break; fi
  sleep 3
done
host cat "$media/Output/coast.mp4" > "$fixture/coast.mp4"
ffprobe -v error -show_streams -show_format -of json "$fixture/coast.mp4" | jq -e '
  any(.streams[]; .codec_name=="h264") and any(.streams[]; .codec_name=="aac") and
  ((.format.duration|tonumber) > 13)' >/dev/null
host cat "$media/Watch/coast.mkv" | cmp - "$fixture/coast.mkv"
echo "Converted MKV to H.264 and AAC in MP4 and retained the source"
host docker exec -u 1000:1000 "$container" sh -ec 'echo saved > /config/ci-marker'
umbrel files.createDirectory.mutate --path /Home/Recordings >/dev/null
umbrel files.createDirectory.mutate --path /Home/Recordings/Library >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"input","sourcePath":"/Home/Recordings"}]' \
  --environment '[{"name":"AUTOMATED_CONVERSION","value":"0"}]' >/dev/null
for attempt in {1..90}; do
  if web test -d /storage/Library 2>/dev/null && [[ $(web printenv AUTOMATED_CONVERSION) == 0 ]]; then break; fi
  sleep 2
done
wait_ready
web test -d /storage/Library
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
test "$(web printenv AUTOMATED_CONVERSION)" = 0
test "$(web cat /config/ci-marker)" = saved
web test -d /storage/Library
host docker inspect "$container" | jq -e 'any(.[0].Mounts[]; .Destination=="/storage" and .RW==false)' >/dev/null
host cat "$media/Output/coast.mp4" | cmp - "$fixture/coast.mp4"
host cat "$media/Watch/coast.mkv" | cmp - "$fixture/coast.mkv"
desktop
echo "Verified HandBrake on $arch after folder change, disable and restart"
