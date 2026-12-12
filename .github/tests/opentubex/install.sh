#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenTubeX check failed at line %s\n" "$LINENO" >&2' ERR
umask 077

app=denny-opentubex
web=${app}_web_1
fixture="$RUNNER_TEMP/opentubex"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec opentubex-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name OpenTubeX --password disposable-opentubex-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenTubeX'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8937' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8937"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" \
    --resolve "$domain:443:127.0.0.1" --resolve "$domain:8937:127.0.0.1" \
    --max-time 20 -sS "$@"
}
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
ready() {
  for attempt in {1..90}; do
    if client "$origin/api/v1/stats" 2>/dev/null | jq -e '.software.name == "invidious"' >/dev/null &&
       [[ $(host docker exec "$web" wget -qO- http://companion:8282/healthz 2>/dev/null) == OK ]]; then
      return 0
    fi
    sleep 2
  done
  return 1
}
cluster_id() {
  host docker exec "${app}_db_1" psql -U invidious -d invidious -AtXc 'SELECT system_identifier FROM pg_control_system()'
}

echo 'Opening OpenTubeX through Umbrel HTTPS'
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-opentubex-host"}' "https://$domain/trpc/user.login" -o /dev/null
ready
for path in / /self-hosted.js /api/v1/stats /companion/latest_version; do
  [[ $(request -o /dev/null -w '%{http_code}' "$origin$path") == 302 ]]
done

client "$origin/" -o "$fixture/index.html"
grep -q 'src="self-hosted.js"' "$fixture/index.html"
bundle=$(grep -oE 'web\.[0-9a-f]+\.js' "$fixture/index.html")
client "$origin/$bundle" -o "$fixture/bundle.js"
[[ -s $fixture/bundle.js ]]
client "$origin/static/manifest.json" | jq -e '.name == "OpenTubeX"' >/dev/null
client "$origin/self-hosted.js" | grep -q "invidious: 'true'"
# Companion must be reachable through the frontend and enforce its own internal API key.
[[ $(request -b "$fixture/cookies" -H "Origin: $origin" --json '{}' -o /dev/null -w '%{http_code}' "$origin/companion/youtubei/v1/player") == 401 ]]

echo 'Checking service isolation and application data'
for service in web invidious companion db; do
  host docker inspect "${app}_${service}_1" | jq -e '.[0] |
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys | all(startswith("denny-opentubex_")))' >/dev/null
done
host docker inspect "${app}_companion_1" | jq -e '.[0] |
  .HostConfig.ReadonlyRootfs and
  (.Mounts | any(.Destination == "/var/tmp/youtubei.js" and .RW))' >/dev/null
host docker inspect "${app}_db_1" | jq -e '.[0] |
  (.NetworkSettings.Networks | keys == ["denny-opentubex_database"]) and
  (.Mounts | any(.Destination == "/var/lib/postgresql" and .RW))' >/dev/null
host docker exec "${app}_db_1" psql -U invidious -d invidious -v ON_ERROR_STOP=1 -c 'SELECT id FROM public.channels LIMIT 0'
before=$(cluster_id)
[[ $before =~ ^[0-9]+$ ]]

echo 'Restarting the complete app and checking the PostgreSQL cluster'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(cluster_id) == "$before" ]]
client "$origin/static/manifest.json" | jq -e '.name == "OpenTubeX"' >/dev/null

# Test search separately so a playback outage is distinguishable from a missing backend.
if client --max-time 25 "$origin/api/v1/search?q=OpenTubeX&type=video" -o "$fixture/search.json" 2>/dev/null &&
   jq -e 'any(.[]; .type == "video" and (.videoId | length > 0))' "$fixture/search.json" >/dev/null; then
  echo 'Invidious returned YouTube search results.'
else
  echo '::notice::YouTube search unavailable from this runner.'
fi

# The companion's HTTP listener starts before its background initialization finishes.
# Wait for the public trailer to become available. Some CI network addresses are
# rate-limited by YouTube, so report external availability separately from routing.
trailer="$fixture/trailer.json"
for attempt in {1..5}; do
  status=$(request -b "$fixture/cookies" -H "Origin: $origin" --max-time 35 -o "$trailer" \
    -w '%{http_code}' "$origin/api/v1/videos/cKilnnScH9U?local=true" || true)
  if [[ $status == 200 ]] && jq -e '.videoId == "cKilnnScH9U" and ((.formatStreams // []) + (.adaptiveFormats // []) | length > 0)' "$trailer" >/dev/null; then
    echo 'The video API returned stream metadata for the OpenTubeX trailer.'
    stream=$(jq -r '[(.formatStreams[], .adaptiveFormats[]) | .url | select(startswith("/videoplayback?") or startswith("/companion/videoplayback?"))][0] // empty' "$trailer")
    if [[ -n $stream ]] && client --range 0-4095 --max-filesize 1048576 --max-time 20 \
      -o "$fixture/sample" -D "$fixture/headers" "$origin$stream" 2>/dev/null &&
      grep -qiE '^content-type: (video|audio)/' "$fixture/headers" && [[ -s $fixture/sample ]]; then
      echo 'Received media bytes over the authenticated HTTPS proxy.'
    else
      echo '::notice::Stream metadata received, but a media range could not be verified.'
    fi
    exit 0
  fi
  echo "Trailer lookup $attempt returned HTTP $status"
  if [[ $status == 401 || $status == 403 || $status == 302 ]]; then exit 1; fi
  if grep -qiE 'sign in to confirm|blocking requests|not a bot|too many requests' "$trailer"; then
    echo '::notice::YouTube limited access from this runner.'
    exit 0
  fi
  if grep -qiE 'companion is starting|please wait until' "$trailer"; then
    echo 'Companion is still initializing.'
  fi
  if (( attempt < 5 )); then sleep 16; fi
done
# Check for local configuration errors without printing upstream URLs or session data.
host docker logs --tail 350 "${app}_companion_1" >"$fixture/companion.log" 2>&1
if grep -Eqi 'read-only file system|permission denied|EACCES|invalid secret key' "$fixture/companion.log"; then
  echo '::error::Check the companion cache permissions and service configuration.'
  exit 1
fi
if grep -Eqi 'failed to validate|no valid format|failed to get valid PO token|status 403|no URLs found' "$fixture/companion.log"; then
  echo '::notice::Companion could not validate the YouTube stream during startup. See iv-org/invidious-companion#413.'
else
  echo '::notice::YouTube stream metadata unavailable from this runner.'
fi
