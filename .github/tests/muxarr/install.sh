set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/kirovair/muxarr:0.9.24@sha256:17d5986bd5ae324b2d4be52acc51fd1368b916ca39dada2d43f7bc41323b20f2
docker network create --internal studio
mkdir config media
sudo chown 1000:1000 config media
docker run -d --name lab --network studio --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 -v "$PWD/config:/config" -v "$PWD/media:/media" -e UMASK=077 ghcr.io/kirovair/muxarr:0.9.24@sha256:17d5986bd5ae324b2d4be52acc51fd1368b916ca39dada2d43f7bc41323b20f2
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab):8183
for n in {1..70};do curl -fs "$url/health" -o /dev/null && break;sleep 1;done
curl -fs "$url/health" -o /dev/null
docker exec lab ffmpeg -v error -f lavfi -i testsrc2=size=480x270:rate=15 -f lavfi -i anullsrc=r=44100:cl=stereo -map 0:v -map 1:a -map 1:a -metadata:s:a:0 language=eng -metadata:s:a:1 language=fra -c:v libx264 -preset ultrafast -c:a aac -t 15 /media/Coast.mkv
python3 .github/tests/muxarr/browser.py "$url" fresh
