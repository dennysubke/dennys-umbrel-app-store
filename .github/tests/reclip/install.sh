#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-reclip
web=denny-reclip_web_1
fixture="$RUNNER_TEMP/reclip-ci"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec reclip-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name ReClip --password disposable-reclip-ci >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ReClip'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8934' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
origin="https://$domain:8934"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 60 -sS "$@"; }
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
ready() {
  for attempt in {1..90}; do
    if client "$origin/" -o "$fixture/page" 2>/dev/null && grep -q '<title>ReClip' "$fixture/page"; then return; fi
    sleep 2
  done
  return 1
}
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-reclip-ci"}' "https://$domain/trpc/user.login" -o /dev/null
ready
[[ $(request -w '%{http_code}' -o /dev/null "$origin/") == 302 ]]
[[ $(host docker exec "$web" id -u) == 1000 ]]
host docker exec "$web" deno --version
host docker exec "$web" yt-dlp --version

media_url=http://127.0.0.1:18800/reclip-sample.mp4
serve_media() {
  host docker exec "$web" mkdir -p /tmp/reclip-test
  host docker exec "$web" ffmpeg -v error -y -f lavfi -i color=c=orange:s=160x90:r=8 \
    -f lavfi -i sine=frequency=440:sample_rate=44100 -t 1 -c:v mpeg4 -c:a aac /tmp/reclip-test/reclip-sample.mp4
  for profile in 160x90 96x54; do
    host docker exec "$web" ffmpeg -y -v error -i /tmp/reclip-test/reclip-sample.mp4 -s "$profile" \
      -c:v libx264 -threads 1 -c:a aac -hls_time 1 -hls_list_size 0 "/tmp/reclip-test/$profile.m3u8"
  done
  # The source supplies a resolution for each variant and omits the optional CODECS attribute.
  host docker exec "$web" sh -c 'printf "%s\n" "$@" > /tmp/reclip-test/reclip-quality.m3u8' sh \
    '#EXTM3U' '#EXT-X-STREAM-INF:BANDWIDTH=200000,RESOLUTION=160x90' '160x90.m3u8' \
    '#EXT-X-STREAM-INF:BANDWIDTH=100000,RESOLUTION=96x54' '96x54.m3u8'
  host docker exec -d "$web" python -m http.server 18800 --bind 127.0.0.1 --directory /tmp/reclip-test
}
post() { client -H 'Content-Type: application/json' --data "$2" "$origin/api/$1"; }
convert() {
  local mode=$1 extension=$2 format_id=${3:-} url=${4:-$media_url} job state done=false kind
  job=$(post download "$(jq -nc --arg url "$url" --arg format "$mode" --arg fmt "$format_id" \
    '{url:$url,format:$format,format_id:$fmt}')" | jq -er .job_id)
  for attempt in {1..60}; do
    state=$(client "$origin/api/status/$job")
    case $(jq -r .status <<<"$state") in
      done) done=true; break ;;
      error) jq -r .error <<<"$state" >&2; return 1 ;;
    esac
    sleep 1
  done
  [[ $done == true ]]
  filename=$(jq -er .filename <<<"$state")
  [[ $filename == *."$extension" ]]
  client "$origin/api/file/$job" -o "$fixture/browser.$extension"
  path="/app/downloads/$job - $filename"
  [[ $(sha256sum "$fixture/browser.$extension" | cut -d ' ' -f1) == "$(host docker exec "$web" sha256sum "$path" | cut -d ' ' -f1)" ]]
  kind=$(host docker exec "$web" ffprobe -v error -show_entries stream=codec_type,codec_name,height -of json "$path")
  if [[ $mode == audio ]]; then
    jq -e '(.streams | length) == 1 and .streams[0].codec_name == "mp3"' <<<"$kind" >/dev/null
  else
    jq -e 'any(.streams[]; .codec_type == "video") and any(.streams[]; .codec_type == "audio")' <<<"$kind" >/dev/null
    if [[ -n $format_id ]]; then jq -e 'any(.streams[]; .height == 54)' <<<"$kind" >/dev/null; fi
  fi
}
serve_media
quality_url=http://127.0.0.1:18800/reclip-quality.m3u8
format=$(post info "$(jq -nc --arg url "$quality_url" '{url:$url}')" |
  jq -er 'select([.formats[].height] == [90,54]) | .formats[] | select(.height == 54) | .id')
convert video mp4 "$format" "$quality_url"
convert audio mp3
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
umbrel files.list.query --path /Home/Downloads/ReClip | jq -e \
  'any(.. | objects; (.name? // "") | endswith(".mp4")) and any(.. | objects; (.name? // "") | endswith(".mp3"))' >/dev/null

umbrel files.createDirectory.mutate --path /Home/ReClip-audio >/dev/null
umbrel files.createDirectory.mutate --path /Home/ReClip-audio/folder-marker >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"downloads","sourcePath":"/Home/ReClip-audio"}]' >/dev/null
for attempt in {1..60}; do
  if host docker exec "$web" test -d /app/downloads/folder-marker 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$web" test -d /app/downloads/folder-marker
ready
serve_media
convert audio mp3
umbrel files.list.query --path /Home/ReClip-audio | jq -e 'any(.. | objects; (.name? // "") | endswith(".mp3"))' >/dev/null
