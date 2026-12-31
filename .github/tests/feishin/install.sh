set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab records >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/jeffvli/feishin:1.17.0@sha256:6c75a4d3b99065ac245e2eb2b693fde3e5f2a6fe41c9e255da4fcb8948071965
pull_checked deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f
mkdir -p "$fixture/music" "$fixture/db"
python3 .github/tests/feishin/draw.py "$fixture/music"
chmod -R a+rX "$fixture/music"
sudo chown 1000:1000 "$fixture/db"
sudo chown -R 1000:1000 "$fixture/music"
docker run --rm --network none --user 1000:1000 --cap-drop ALL --entrypoint sh -v "$fixture/music:/music" deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f -ec 'for d in /music/*;do album=${d##*/}; ffmpeg -loglevel error -f lavfi -i anullsrc=r=44100:cl=stereo -t 36 -metadata title="$album" -metadata album="$album" -metadata artist="Paper Coast" -metadata date=2025 -metadata genre=Ambient -c:a flac "$d/01.flac";done'
docker run -d --name records --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -v "$fixture/music:/music:ro" -v "$fixture/db:/data" -p 127.0.0.1:14533:4533 -e ND_ENABLEEXTERNALSERVICES=false -e ND_ENABLEINSIGHTSCOLLECTOR=false -e ND_ENABLEGRAVATAR=false -e ND_SCANNER_SCHEDULE=0 deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f
for n in {1..80};do curl -fs http://127.0.0.1:14533/ping -o /dev/null && break;sleep 1;done
curl -fs http://127.0.0.1:14533/ping -o /dev/null
docker run -d --name lab --read-only --tmpfs /tmp:rw,noexec,size=64m --tmpfs /etc/nginx/conf.d:rw,noexec,uid=101,gid=101,size=1m -p 127.0.0.1:19180:9180 --cap-drop ALL --security-opt no-new-privileges -e ANALYTICS_DISABLED=true -e SERVER_TYPE=navidrome ghcr.io/jeffvli/feishin:1.17.0@sha256:6c75a4d3b99065ac245e2eb2b693fde3e5f2a6fe41c9e255da4fcb8948071965
url=http://127.0.0.1:19180
for n in {1..45};do curl -fs "$url/settings.js" | grep -q 'ANALYTICS_DISABLED = "true"' && break;sleep 1;done
curl -fs "$url/settings.js" | grep -q 'ANALYTICS_DISABLED = "true"'
python3 .github/tests/feishin/browser.py "$url" fresh
