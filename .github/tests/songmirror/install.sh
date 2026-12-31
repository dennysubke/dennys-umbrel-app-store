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
pull_checked ghcr.io/ahnafnafee/songmirror:sha-9b4a95a@sha256:d65cc8eb95c4c8165b974b66c06ad46b5bb74659d52ab471c539103613a929e5
pull_checked deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f
mkdir -p "$fixture/music" "$fixture/db"
python3 .github/tests/songmirror/draw.py "$fixture/music"
chmod -R a+rX "$fixture/music"
sudo chown 1000:1000 "$fixture/db"
sudo chown -R 1000:1000 "$fixture/music"
docker run --rm --network none --user 1000:1000 --cap-drop ALL --entrypoint sh -v "$fixture/music:/music" deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f -ec 'for d in /music/*;do album=${d##*/}; ffmpeg -loglevel error -f lavfi -i anullsrc=r=44100:cl=stereo -t 36 -metadata title="$album" -metadata album="$album" -metadata artist="Paper Coast" -metadata date=2025 -metadata genre=Ambient -c:a flac "$d/01.flac";done'
docker run -d --name records --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -v "$fixture/music:/music:ro" -v "$fixture/db:/data" -p 127.0.0.1:14533:4533 -e ND_ENABLEEXTERNALSERVICES=false -e ND_ENABLEINSIGHTSCOLLECTOR=false -e ND_ENABLEGRAVATAR=false -e ND_SCANNER_SCHEDULE=0 deluan/navidrome:0.66.0@sha256:3df0fca81d2b81d3ccff31ab654dff091f87925aaf88ff1724fc4a6baed2e04f
for n in {1..80};do curl -fs http://127.0.0.1:14533/ping -o /dev/null && break;sleep 1;done
curl -fs http://127.0.0.1:14533/ping -o /dev/null
mkdir state media
sudo chown 1000:1000 state media
export SONGMIRROR_AUTH_PASSWORD=$(openssl rand -hex 18)
docker run -d --name lab --read-only --tmpfs /tmp:rw,nosuid,nodev,size=256m --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -v "$PWD/state:/data" -v "$PWD/media:/music" -e SONGMIRROR_AUTH_USERNAME=owner -e SONGMIRROR_AUTH_PASSWORD -e SONGMIRROR_DOWNLOAD_DIR=/music -p 127.0.0.1:18888:8080 ghcr.io/ahnafnafee/songmirror:sha-9b4a95a@sha256:d65cc8eb95c4c8165b974b66c06ad46b5bb74659d52ab471c539103613a929e5
url=http://127.0.0.1:18888
for n in {1..70};do curl -fs "$url/health" -o /dev/null && break;sleep 1;done
curl -fs "$url/health" -o /dev/null
export DETECTOR_IP=$(docker inspect -f '{{.NetworkSettings.Networks.bridge.IPAddress}}' records)
python3 .github/tests/songmirror/browser.py "$url" fresh
